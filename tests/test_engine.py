import random

import pytest

from showdown.bots import HeuristicBot, p_at_least
from showdown.cards import load_cards, parse_chart
from showdown.effects import Mods, View, run_effects
from showdown.game import Game, PlayerState, RollContext, Team
from showdown.original_strategy import BY_NAME, ORIGINAL_CARDS, deck, random_deck
from showdown.rules import BASIC, Rules

CARDS = {c.name: c for c in load_cards("data/original_2002_cards.csv")}
CELTICS = ["Kenny Anderson", "Paul Pierce", "Antoine Walker", "Vitaly Potapenko", "Mark Blount",
           "Randy Brown", "Eric Williams", "Milt Palacio"]
MAVS = ["Steve Nash", "Michael Finley", "Juwan Howard", "Shawn Bradley", "Danny Manning",
        "Tim Hardaway", "Greg Buckner", "Eduardo Najera"]


def team(name, names, cards=None):
    return Team(name, [CARDS[n] for n in names], cards or [])


def started_game(seed=0, hand_a=(), hand_b=()):
    """A game set up through Q1 lineups, with chosen hands."""
    g = Game(team("A", CELTICS), HeuristicBot(), team("B", MAVS), HeuristicBot(), rng=random.Random(seed))
    g.setup()
    g.quarter = 1
    g.set_lineups(0)
    g.sides[0].hand = [BY_NAME[n] for n in hand_a]
    g.sides[1].hand = [BY_NAME[n] for n in hand_b]
    return g


# ---------------------------------------------------------------- player cards
def test_all_original_charts_parse_and_cover_every_total():
    assert len(CARDS) == 50
    for card in CARDS.values():
        for total in range(1, 60):
            card.result(total)


def test_chart_gap_rejected():
    with pytest.raises(ValueError):
        parse_chart("1-7:2/0/1|8-12:3/0/2|16-19:4/1/3|20+:5/1/4")


def test_lookup_and_floor():
    pierce = CARDS["Paul Pierce"]
    assert pierce.result(-5).pts == 2
    assert pierce.result(22).pts == 12
    assert pierce.result(21).pts == 9


def test_markers_cancel():
    ps = PlayerState(CARDS["Paul Pierce"])
    ps.add_marker(True); ps.add_marker(True); ps.add_marker(False)
    assert ps.markers == 1


def test_p_at_least():
    assert p_at_least(16, 0) == 0.25
    assert p_at_least(1, -30) == 1.0


# ---------------------------------------------------------------- strategy cards
def test_fifty_original_cards():
    assert len(ORIGINAL_CARDS) == 50
    assert sum(c.kind == "offense" for c in ORIGINAL_CARDS) == 30
    assert sum(c.kind == "defense" for c in ORIGINAL_CARDS) == 20


@pytest.mark.parametrize("card", ORIGINAL_CARDS, ids=lambda c: c.num)
def test_branch_probabilities_sum_to_one(card):
    assert abs(sum(p for p, _ in card.bundles()) - 1) < 1e-9


@pytest.mark.parametrize("card", ORIGINAL_CARDS, ids=lambda c: c.num)
def test_every_card_can_be_valued_and_resolved(card):
    """Value and resolve each card in every matchup where it is playable."""
    bot = HeuristicBot()
    played = 0
    for seed in range(3):
        for pos in ("PG", "SG", "SF", "PF", "C"):
            g = started_game(seed, hand_a=[card.name] * 3, hand_b=[card.name] * 3)
            offense = card.kind == "offense"
            att, dfn = (g.sides[0], g.sides[1])
            ctx = RollContext(g, att, dfn, pos, "power")
            gain = bot.card_gain(ctx, card, offense)
            if gain is None:
                continue
            g.play_card(att if offense else dfn, att.hand[0] if offense else dfn.hand[0], ctx, offense)
            played += 1
    # cards needing Speed/Power 14+/15+/16+, hot markers, double-teams, cold opponents, big assist banks or
    # last-quarter benching can't be played in a fresh Q1 game with these rosters
    situational = {"S03", "S06", "S11", "S15", "S22", "S30", "S31", "S32", "S36", "S45", "S50"}
    assert played > 0 or card.num in situational


def test_and_one_and_tough_shot():
    g = started_game(hand_a=["And One!"], hand_b=["Tough Shot"])
    a, b = g.sides
    ctx = RollContext(g, a, b, "SF", "speed")
    g.play_card(a, a.hand[0], ctx, offense=True)
    assert a.score == 1
    g.play_card(b, b.hand[0], ctx, offense=False)
    assert ctx.mods.d_pts == -3 and ctx.mods.d_reb == 1


def test_this_is_my_house_zeroes_points_and_costs_a_discard():
    g = started_game(hand_b=["This Is My House!", "Good D!"])
    a, b = g.sides
    # Bradley (C, 4/13) vs Blount (C, 5/8): Bradley lacks Speed -> unplayable
    ctx = RollContext(g, a, b, "C", "power")
    assert not BY_NAME["This Is My House!"].can_play(View(ctx, False))
    # give the defender a big edge with a quarter buff, then it's playable
    b.quarter_buffs.append((lambda ps: True, 0, 5))
    assert BY_NAME["This Is My House!"].can_play(View(ctx, False))
    g.play_card(b, b.hand[0], ctx, offense=False)
    assert ctx.mods.zero_pts and b.hand == [] and len(b.discard) == 2


def test_double_team_relief():
    g = started_game(hand_b=["All Over the Place"])
    a, b = g.sides
    b.double_team = ("SG", "PG")  # PG helps the SG
    ctx = RollContext(g, a, b, "PG", "speed")
    before = ctx.def_stat("speed")
    card = BY_NAME["All Over the Place"]
    if card.can_play(View(ctx, False)):
        g.play_card(b, b.hand[0], ctx, offense=False)
        assert ctx.def_stat("speed") == before + 3


def test_quarter_buff_applies_to_others_only():
    g = started_game(hand_a=["It's My Job-It's What I Do"])
    a, b = g.sides
    ctx = RollContext(g, a, b, "PG", "speed")
    pg_before = ctx.off_stat("speed")
    g.play_card(a, a.hand[0], ctx, offense=True)
    assert ctx.mods.zero_pts
    assert ctx.off_stat("speed") == pg_before  # this player excluded
    ctx_sf = RollContext(g, a, b, "SF", "speed")
    assert ctx_sf.off_stat("speed") == a.lineup["SF"].card.speed + 1


# ---------------------------------------------------------------- full games
@pytest.mark.parametrize("rules", [Rules(), BASIC])
def test_full_games_are_consistent(rules):
    rng = random.Random(7)
    for _ in range(25):
        g = Game(team("A", CELTICS, random_deck(rng, 40)), HeuristicBot(),
                 team("B", MAVS, random_deck(rng, 40)), HeuristicBot(), rules=rules, rng=rng)
        r = g.play()
        for i in range(2):
            assert sum(r.quarter_scores[i]) == r.scores[i]
            rolls = sum(v[3] for v in r.box[i].values())
            assert rolls == 5 * (rules.quarters + r.overtimes)
        for side in g.sides:
            assert len(side.hand) + len(side.library) + len(side.discard) == 40
            assert 0 <= side.assists <= rules.assist_track_max


def test_cards_get_played():
    rng = random.Random(5)
    played = []
    for _ in range(20):
        g = Game(team("A", CELTICS, random_deck(rng, 40)), HeuristicBot(),
                 team("B", MAVS, random_deck(rng, 40)), HeuristicBot(), rng=rng)
        r = g.play()
        played += r.cards_played[0] + r.cards_played[1]
    assert len(played) / 40 > 8  # most of the ~16 cards seen per game get used


def test_stronger_team_wins_more():
    weak = ["Bryce Drew", "DerMarr Johnson", "Eric Williams", "Jerome Moiso", "Evan Eschmeyer"]
    strong = ["Andre Miller", "Michael Finley", "Paul Pierce", "Antoine Walker", "Elden Campbell"]
    rng = random.Random(11)
    wins = sum(Game(team("S", strong), HeuristicBot(), team("W", weak), HeuristicBot(), rng=rng).play().winner == 0
               for _ in range(200))
    assert wins > 190


# ---------------------------------------------------------------- deckbuilding / hooks
def test_deckbuild_respects_limits():
    from showdown.deckbuild import build_deck, sample_gains
    rng = random.Random(2)
    roster = [CARDS[n] for n in MAVS]
    gains = sample_gains(roster, ORIGINAL_CARDS, lambda r: team("O", CELTICS, random_deck(r)), rng, games=1)
    deck_ = build_deck(gains, ORIGINAL_CARDS, 40, rng)
    assert len(deck_) == 40
    from collections import Counter
    assert max(Counter(c.name for c in deck_).values()) <= 4
    limited = build_deck(gains, ORIGINAL_CARDS, 40, rng, available={"Jumper": 1, "Tough Shot": 2})
    assert len(limited) == 40
    counts = Counter(c.name for c in limited)
    assert counts["Jumper"] <= 1 and counts["Tough Shot"] <= 2


def test_handicaps_apply():
    from showdown.game import Handicap
    g = Game(team("A", CELTICS), HeuristicBot(), team("B", MAVS), HeuristicBot(), rng=random.Random(1))
    g.handicaps[0] = Handicap(start_assists=4)
    g.setup()
    assert g.sides[0].assists == 4 and g.sides[1].assists == 0
