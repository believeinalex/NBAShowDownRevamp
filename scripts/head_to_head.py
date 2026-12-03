"""Bot A (kwargs) vs bot B (kwargs) on identical random lineups/decks, sides swapped.

usage: python scripts/head_to_head.py '<json kwargs A>' '<json kwargs B>' [pairs]
"""
import json
import multiprocessing as mp
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.calibrate import lineup  # noqa: E402
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.original_strategy import random_deck  # noqa: E402


def pair(args):
    seed, ka, kb = args
    rng = random.Random(seed)
    taken = set()
    x, y = lineup(rng, taken), lineup(rng, taken)
    dx, dy = random_deck(rng), random_deck(rng)
    margin, wins = 0.0, 0.0
    for swap in (False, True):
        bots = [HeuristicBot(**ka), HeuristicBot(**kb)]
        if swap:
            bots.reverse()
        r = Game(Team("X", x, dx), bots[0], Team("Y", y, dy), bots[1], rng=random.Random(seed * 3 + 1)).play()
        m = r.scores[0] - r.scores[1]
        a_margin = -m if swap else m
        margin += a_margin
        wins += 1 if a_margin > 0 else 0.5 if a_margin == 0 else 0
    return margin / 2, wins / 2


def compare(ka, kb, pairs=2000):
    with mp.Pool(mp.cpu_count()) as pool:
        res = pool.map(pair, [(s, ka, kb) for s in range(pairs)])
    margins = [m for m, _ in res]
    return statistics.mean(margins), statistics.stdev(margins) / len(margins) ** 0.5, \
        statistics.mean(w for _, w in res)


if __name__ == "__main__":
    ka, kb = json.loads(sys.argv[1]), json.loads(sys.argv[2])
    pairs = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
    m, se, w = compare(ka, kb, pairs)
    print(f"A vs B: margin {m:+.2f} ± {se:.2f}, A win rate {w:.1%}")
