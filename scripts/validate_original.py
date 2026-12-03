"""Validate the engine against the original card pricing.

Plays many games between random legal 5-man lineups drawn from the original
cards (no strategy cards: their texts are unknown), then fits each player's
contribution to final margin (RAPM-style ridge regression on +1/-1 indicators)
and compares it with the printed Point Value.

usage: python scripts/validate_original.py [games] [seed]
"""
import multiprocessing as mp
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.cards import POSITIONS, load_cards  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.rules import Rules  # noqa: E402

CARDS = load_cards(Path(__file__).resolve().parents[1] / "data/original_2002_cards.csv")
IDX = {c.name: i for i, c in enumerate(CARDS)}


def random_lineup(rng, taken):
    lineup = []
    for pos in rng.sample(POSITIONS, 5):
        options = [c for c in CARDS if c.can_play(pos) and c.name not in taken]
        pick = rng.choice(options)
        taken.add(pick.name)
        lineup.append(pick)
    return lineup


def worker(args):
    seed, n = args
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        taken = set()
        a, b = random_lineup(rng, taken), random_lineup(rng, taken)
        g = Game(Team("A", a), HeuristicBot(), Team("B", b), HeuristicBot(), rules=Rules(), rng=rng)
        r = g.play()
        rows.append(([IDX[c.name] for c in a], [IDX[c.name] for c in b], r.scores[0] - r.scores[1]))
    return rows


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    procs = mp.cpu_count()
    chunks = [(seed * 1000 + i, games // procs) for i in range(procs)]
    with mp.Pool(procs) as pool:
        rows = [row for part in pool.map(worker, chunks) for row in part]

    X = np.zeros((len(rows), len(CARDS)))
    y = np.zeros(len(rows))
    for k, (a, b, margin) in enumerate(rows):
        X[k, a] += 1
        X[k, b] -= 1
        y[k] = margin
    lam = 50.0
    v = np.linalg.solve(X.T @ X + lam * np.eye(len(CARDS)), X.T @ y)  # pts/game vs average player
    cost = np.array([c.points for c in CARDS], float)
    r = np.corrcoef(v, cost)[0, 1]
    slope, intercept = np.polyfit(v, cost, 1)
    print(f"games={len(rows)}  margin sd={y.std():.1f}  corr(value, cost)={r:.3f}  R2={r*r:.3f}")
    print(f"linear price: cost ≈ {intercept:.0f} + {slope:.1f} × (pts/game over average player)\n")
    print(f"{'player':22} {'cost':>5} {'val/g':>6} {'fair':>5} {'diff':>5}")
    order = np.argsort(-v)
    for i in order:
        fair = intercept + slope * v[i]
        print(f"{CARDS[i].name[:22]:22} {int(cost[i]):5} {v[i]:+6.2f} {fair:5.0f} {int(cost[i] - fair):+5d}")


if __name__ == "__main__":
    main()
