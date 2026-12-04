"""Ready-made lane teams: a roster and a 25-card deck that mimic a drafter who forced one lane.

Used by the lane gauntlet (scripts/sim_lanes.py) and the web practice tool.
  * players: a 15-player draft pool from the cube, tilted toward the lane, then the best
    lane-leaning legal roster (9 players);
  * deck: a 32-card pool from the cube's strategy cards, tilted toward the lane, then the
    25 strongest by measured card power (in-lane power for lane cards).
Lane "G" is a lane-agnostic "good stuff" team.
"""
from __future__ import annotations

import random
from functools import lru_cache
from pathlib import Path

from .cards import load_cards
from .draft import LANE_KEYWORD, build_roster, load_power
from .game import Team
from .new_strategy import LANES, cube_list

ROOT = Path(__file__).resolve().parents[1]
LANE_SET = [l for l in LANES if l != "N"] + ["G"]
NAMES = dict(LANES, G="Good stuff")


@lru_cache(maxsize=None)
def players():
    return tuple(load_cards(ROOT / "data/cube_players.csv"))


@lru_cache(maxsize=None)
def strategy():
    return tuple(cube_list())


@lru_cache(maxsize=None)
def power():
    return load_power(ROOT / "analysis/output/card_power.txt")


def weighted_sample(items, weights, k, rng):
    items, weights = list(items), list(weights)
    out = []
    for _ in range(min(k, len(items))):
        i = rng.choices(range(len(items)), weights=weights)[0]
        out.append(items.pop(i))
        weights.pop(i)
    return out


def player_pool(lane, rng, n=15):
    pool = players()
    if lane == "H":
        star = rng.choice([p for p in pool if p.points >= 1100])
        rest = [p for p in pool if p is not star]
        w = [1.6 if p.points <= 400 else 1.0 for p in rest]
        return [star] + weighted_sample(rest, w, n - 1, rng)
    if lane in LANE_KEYWORD:
        word = LANE_KEYWORD[lane]
        # Microwave players are cheap bench scorers and most Heat Check cards work on anyone,
        # so a Heat Check drafter only leans toward them (the playtest M drafter started stars)
        w = [(2.0 if lane == "M" else 4.0) if word in p.keywords else 1.0 for p in pool]
    elif lane == "E":  # one go-to scorer and a cheap supporting cast (the playtest E drafter's plan)
        star = rng.choice([p for p in pool if p.points >= 900])
        rest = [p for p in pool if p is not star]
        return [star] + weighted_sample(rest, [1.6 if p.points <= 450 else 1.0 for p in rest], n - 1, rng)
    else:
        w = [1.0] * len(pool)
    return weighted_sample(pool, w, n, rng)


def card_power(c, lane):
    pin, poff = power().get(c.num, (1.0, 1.0))
    return pin if (c.lane == lane or c.lane == "N") else poff


def make_deck(lane, rng, pool_size=32, size=25):
    cards = strategy()
    w = [5.0 if c.lane == lane else 2.0 if c.lane == "N" else 1.0 for c in cards]
    if lane == "G":
        w = [1.0] * len(cards)
    pool = weighted_sample(cards, w, pool_size, rng)
    pool.sort(key=lambda c: -(card_power(c, lane) + rng.gauss(0, 0.2)))
    return pool[:size]


def make_team(lane, seed, name=None):
    rng = random.Random(seed)
    for _ in range(20):
        try:
            roster = build_roster(player_pool(lane, rng), size=9,
                                  lane=None if lane == "G" else lane, weight=0 if lane in "GM" else 8.0)
            break
        except ValueError:
            continue
    return Team(name or f"{lane}{seed}", roster, make_deck(lane, rng))
