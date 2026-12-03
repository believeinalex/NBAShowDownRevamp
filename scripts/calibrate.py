"""Measure what bot resources are worth, using paired handicap experiments.

For each experiment, play the same seeded game twice: once with the bonus on
side A, once with it on side B, and take half the difference in A's margin.
(Same seeds = common random numbers, which cuts variance a lot.)

usage: python scripts/calibrate.py [pairs]
"""
import multiprocessing as mp
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.cards import POSITIONS, load_cards  # noqa: E402
from showdown.game import Game, Handicap, Team  # noqa: E402
from showdown.original_strategy import random_deck  # noqa: E402

PLAYERS = load_cards(ROOT / "data/original_2002_cards.csv")
EXPERIMENTS = {
    "start_assists=5": (Handicap(start_assists=5), 5, "per banked assist (granted at tip-off)"),
    "roll_bonus=+1": (Handicap(roll_bonus=1), 20, "per +1 on one scoring roll"),
    "reb_per_quarter=1": (Handicap(reb_per_quarter=1), 4, "per rebound"),
}


def lineup(rng, taken):
    out = []
    for pos in rng.sample(POSITIONS, 5):
        pick = rng.choice([c for c in PLAYERS if c.can_play(pos) and c.name not in taken])
        taken.add(pick.name)
        out.append(pick)
    return out


def one(seed, handicap, bot_kwargs):
    rng = random.Random(seed)
    taken = set()
    a, b = lineup(rng, taken), lineup(rng, taken)
    da, db = random_deck(rng), random_deck(rng)
    margins = []
    for side in (0, 1):
        g = Game(Team("A", a, da), HeuristicBot(**bot_kwargs), Team("B", b, db), HeuristicBot(**bot_kwargs),
                 rng=random.Random(seed * 7 + 1))
        g.handicaps[side] = handicap
        r = g.play()
        margins.append(r.scores[0] - r.scores[1])
    return (margins[0] - margins[1]) / 2


def worker(args):
    name, start, n, bot_kwargs = args
    h, units, _ = EXPERIMENTS[name]
    return [one(start + i, h, bot_kwargs) / units for i in range(n)]


def run(pairs, bot_kwargs=None):
    bot_kwargs = bot_kwargs or {}
    procs = mp.cpu_count()
    results = {}
    with mp.Pool(procs) as pool:
        for k, name in enumerate(EXPERIMENTS):
            jobs = [(name, 10_000 * k + 1_000_000 * i, pairs // procs, bot_kwargs) for i in range(procs)]
            vals = [v for part in pool.map(worker, jobs) for v in part]
            results[name] = (statistics.mean(vals), statistics.stdev(vals) / len(vals) ** 0.5)
    return results


if __name__ == "__main__":
    pairs = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    for name, (mean, se) in run(pairs).items():
        print(f"{name:20} {mean:+.3f} ± {se:.3f} points  ({EXPERIMENTS[name][2]})")
