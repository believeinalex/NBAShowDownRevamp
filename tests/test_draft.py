import random

from showdown.cards import load_cards
from showdown.draft import DraftBot, best_five, build_roster, load_power, make_packs, run_draft
from showdown.new_strategy import cube_list
from showdown.teambuild import is_legal

PLAYERS = load_cards("data/cube_players.csv")


def test_best_five_respects_cap_and_prefers_value():
    top = sorted(PLAYERS, key=lambda p: -p.sim_value)
    v = best_five(top[:12])
    assert v <= sum(p.sim_value for p in top[:5]) + 1e-9
    assert best_five([]) == 5 * -14.0


def test_small_draft_produces_legal_rosters():
    rng = random.Random(1)
    power = load_power()
    bots = [DraftBot(f"s{i}", power, random.Random(i)) for i in range(4)]
    run_draft(bots, make_packs(PLAYERS, cube_list(), 4, rng))
    for b in bots:
        assert len(b.picks) == 45
        roster = build_roster(b.players())
        assert is_legal(roster)
