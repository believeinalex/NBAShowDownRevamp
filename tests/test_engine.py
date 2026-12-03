import random

import pytest

from showdown.bots import HeuristicBot, p_at_least
from showdown.cards import load_cards, parse_chart
from showdown.game import Game, PlayerState, Team
from showdown.rules import BASIC, Rules
from showdown.strategy import placeholder_deck

CARDS = {c.name: c for c in load_cards("data/original_2002_cards.csv")}


def team(name, names, deck=0):
    return Team(name, [CARDS[n] for n in names], placeholder_deck(deck) if deck else [])


CELTICS = ["Kenny Anderson", "Paul Pierce", "Antoine Walker", "Vitaly Potapenko", "Mark Blount",
           "Randy Brown", "Eric Williams", "Milt Palacio"]
MAVS = ["Steve Nash", "Michael Finley", "Juwan Howard", "Shawn Bradley", "Danny Manning",
        "Tim Hardaway", "Greg Buckner", "Eduardo Najera"]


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
    assert pierce.result(-5).pts == 2  # totals below 1 count as 1
    assert pierce.result(22).pts == 12
    assert pierce.result(21).pts == 9


def test_markers_cancel():
    ps = PlayerState(CARDS["Paul Pierce"])
    ps.add_marker(True); ps.add_marker(True); ps.add_marker(False)
    assert ps.markers == 1


def test_p_at_least():
    assert p_at_least(16, 0) == 0.25
    assert p_at_least(1, -30) == 1.0


@pytest.mark.parametrize("rules", [Rules(), BASIC])
def test_full_games_are_consistent(rules):
    rng = random.Random(7)
    for _ in range(30):
        g = Game(team("A", CELTICS, 25), HeuristicBot(), team("B", MAVS, 25), HeuristicBot(), rules=rules, rng=rng)
        r = g.play()
        for i in range(2):
            assert sum(r.quarter_scores[i]) == r.scores[i]
            rolls = sum(v[3] for v in r.box[i].values())
            assert rolls == 5 * (rules.quarters + r.overtimes)
        assert len(r.quarter_scores[0]) == rules.quarters + r.overtimes
        for side in g.sides:
            assert len(side.hand) + len(side.library) + len(side.discard) == 25
            assert 0 <= side.assists <= rules.assist_track_max


def test_basic_rules_score_is_chart_only():
    rng = random.Random(3)
    g = Game(team("A", CELTICS), HeuristicBot(), team("B", MAVS), HeuristicBot(), rules=BASIC, rng=rng)
    r = g.play()
    for i in range(2):
        assert r.scores[i] == sum(v[0] for v in r.box[i].values())


def test_stronger_team_wins_more():
    weak = ["Bryce Drew", "DerMarr Johnson", "Eric Williams", "Jerome Moiso", "Evan Eschmeyer"]
    strong = ["Andre Miller", "Michael Finley", "Paul Pierce", "Antoine Walker", "Elden Campbell"]
    rng = random.Random(11)
    wins = sum(Game(team("S", strong), HeuristicBot(), team("W", weak), HeuristicBot(), rng=rng).play().winner == 0
               for _ in range(200))
    assert wins > 190
