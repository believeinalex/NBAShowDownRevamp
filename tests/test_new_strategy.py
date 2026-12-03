import random
from dataclasses import replace

import pytest

from showdown.bots import HeuristicBot
from showdown.cards import load_cards
from showdown.effects import View
from showdown.game import Game, RollContext, Team
from showdown.new_strategy import BY_NAME, COPIES, NEW_CARDS, cube_list

ORIG = {c.name: c for c in load_cards("data/original_2002_cards.csv")}
A = ["Kenny Anderson", "Paul Pierce", "Antoine Walker", "Vitaly Potapenko", "Mark Blount", "Randy Brown"]
B = ["Steve Nash", "Michael Finley", "Juwan Howard", "Shawn Bradley", "Danny Manning", "Tim Hardaway"]


def roster(names, kw=None):
    out = []
    for n in names:
        c = ORIG[n]
        if kw:
            c = replace(c, keywords=(kw,))
        out.append(c)
    return out


def game(kw=None, seed=0):
    g = Game(Team("A", roster(A, kw)), HeuristicBot(), Team("B", roster(B, kw)), HeuristicBot(),
             rng=random.Random(seed))
    g.setup()
    g.quarter = 4
    g.set_lineups(0)
    return g


def test_card_counts_and_unique_names():
    assert len({c.name for c in NEW_CARDS}) == len(NEW_CARDS)
    assert len({c.num for c in NEW_CARDS}) == len(NEW_CARDS)
    assert all(c.rarity in COPIES and c.lane for c in NEW_CARDS)
    assert len(cube_list()) == sum(COPIES[c.rarity] for c in NEW_CARDS)


@pytest.mark.parametrize("card", NEW_CARDS, ids=lambda c: c.num)
def test_every_new_card_values_and_resolves(card):
    bot = HeuristicBot()
    for kw in (None, "Sniper", "Bruiser", "Stopper", "Microwave"):
        for pos in ("PG", "SG", "SF", "PF", "C"):
            g = game(kw)
            a, b = g.sides
            for side in (a, b):
                side.hand = [card, card, card]
                side.assists = 7
                for ps in side.lineup.values():
                    ps.markers = 1
            ctx = RollContext(g, a, b, pos, "power")
            offense = card.kind == "offense"
            view = View(ctx, offense)
            assert abs(sum(p for p, _ in card.bundles(view)) - 1) < 1e-9
            gain = bot.card_gain(ctx, card, offense)
            if gain is not None:
                g.play_card(a if offense else b, card, ctx, offense)


def test_if_effect_conditional():
    g = game("Stopper")
    a, b = g.sides
    b.hand = [BY_NAME["Help Defense"]]
    ctx = RollContext(g, a, b, "SF", "speed")
    g.play_card(b, b.hand[0], ctx, offense=False)
    assert ctx.mods.d_pts == -2
    g = game(None)
    a, b = g.sides
    b.hand = [BY_NAME["Help Defense"]]
    ctx = RollContext(g, a, b, "SF", "speed")
    g.play_card(b, b.hand[0], ctx, offense=False)
    assert ctx.mods.d_pts == -1


def test_next_man_up_counts_bench():
    g = game()
    a, b = g.sides
    a.hand = [BY_NAME["Next Man Up"]]
    ctx = RollContext(g, a, b, "PG", "speed")
    g.play_card(a, a.hand[0], ctx, offense=True)
    assert ctx.mods.roll_bonus == min(4, len(a.bench)) == 1


def test_full_games_with_new_cube():
    rng = random.Random(4)
    for _ in range(10):
        deck_a = rng.sample(cube_list(), 25)
        deck_b = rng.sample(cube_list(), 25)
        g = Game(Team("A", roster(A, "Sniper"), deck_a), HeuristicBot(),
                 Team("B", roster(B, "Bruiser"), deck_b), HeuristicBot(), rng=rng)
        r = g.play()
        assert sum(r.quarter_scores[0]) == r.scores[0]
