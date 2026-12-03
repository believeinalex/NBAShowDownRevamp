"""Measure new strategy card power inside and outside each lane.

For each lane, build lane-leaning legal rosters (8 players, 5000 cap, top-5 4000),
play practice games against other lanes' rosters, and record what every card
would gain at every roll (bot expectation). A card's power = expected best gain
over the window a held card waits (see showdown/deckbuild.py).

usage: python scripts/card_power.py [rosters_per_lane] [games_per_roster]
writes: analysis/output/card_power.txt
"""
import multiprocessing as mp
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.cards import load_cards  # noqa: E402
from showdown.deckbuild import HOLD_WINDOW, expected_max, sample_gains  # noqa: E402
from showdown.game import Team  # noqa: E402
from showdown.new_strategy import LANES, NEW_CARDS, cube_list  # noqa: E402
from showdown.teambuild import random_roster  # noqa: E402

import os
PLAYERS = load_cards(os.environ.get("PLAYERS_CSV", ROOT / "data/new_players.csv"))
KW = {"P": "Sniper", "B": "Bruiser", "D": "Stopper", "M": "Microwave"}


def lane_weight(lane):
    if lane in KW:
        word = KW[lane]
        return lambda c: 6.0 if word in c.keywords else 1.0
    if lane == "E":
        return lambda c: 6.0 if c.points <= 250 else 0.5
    return lambda c: 1.0


def lane_roster(lane, rng):
    for _ in range(10):
        try:
            return _lane_roster(lane, rng)
        except ValueError:
            pass
    return random_roster(PLAYERS, rng)


def _lane_roster(lane, rng):
    if lane == "H":
        star = rng.choice([c for c in PLAYERS if c.points >= 1100])
        return random_roster(PLAYERS, rng, weight=lambda c: 2.0 if c.points <= 300 else 1.0, must=[star])
    return random_roster(PLAYERS, rng, weight=lane_weight(lane))


def lane_deck(lane, rng, size=25):
    pool = cube_list()
    w = [4.0 if c.lane == lane else (1.5 if c.lane == "N" else 0.5) for c in pool]
    idx = rng.choices(range(len(pool)), weights=w, k=size)
    return [pool[i] for i in idx]


def worker(args):
    lane, seed, games = args
    rng = random.Random(seed)
    roster = lane_roster(lane, rng)
    other_lanes = [l for l in LANES if l != lane]

    def opponent(r):
        ol = r.choice(other_lanes)
        return Team("opp", lane_roster(ol, r), lane_deck(ol, r))

    return lane, sample_gains(roster, NEW_CARDS, opponent, rng, games=games, practice_deck=lane_deck(lane, rng))


def main():
    per_lane = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    jobs = [(lane, 1000 * k + i, games) for k, lane in enumerate(LANES) for i in range(per_lane)]
    with mp.Pool(mp.cpu_count()) as pool:
        results = pool.map(worker, jobs)
    by_lane = defaultdict(lambda: defaultdict(list))
    for lane, gains in results:
        for name, vals in gains.items():
            by_lane[lane][name].extend(vals)
    rng = random.Random(0)
    lines = [f"card power = expected best gain over a {HOLD_WINDOW}-opportunity hold window (points)",
             f"{'card':34} {'lane':4} {'rar':3} {'in-lane':>7} {'off-lane':>8} {'flag'}"]
    summary = defaultdict(list)
    for c in sorted(NEW_CARDS, key=lambda c: c.num):
        home = c.lane if c.lane != "N" else None
        in_vals = by_lane[home][c.name] if home else [v for l in LANES for v in by_lane[l][c.name]]
        off_vals = [v for l in LANES if l != home for v in by_lane[l][c.name]]
        pin = expected_max(in_vals, HOLD_WINDOW, rng)
        poff = expected_max(off_vals, HOLD_WINDOW, rng)
        target = {"C": (0.8, 2.0), "U": (1.2, 2.6), "R": (1.6, 3.4)}[c.rarity]
        flag = "WEAK" if pin < target[0] else ("STRONG" if pin > target[1] else "")
        if c.lane != "N" and poff > 0.8 * pin and pin > 0:
            flag += " not-lane-specific"
        summary[c.lane].append(pin)
        lines.append(f"{c.num} {c.name[:30]:30} {c.lane:4} {c.rarity:3} {pin:7.2f} {poff:8.2f} {flag}")
    lines.append("")
    for lane, vals in summary.items():
        lines.append(f"lane {LANES[lane]:22} mean in-lane power {np.mean(vals):.2f}")
    out = "\n".join(lines) + "\n"
    (ROOT / "analysis/output/card_power.txt").write_text(out)
    print(out)


if __name__ == "__main__":
    main()
