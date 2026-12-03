"""Price new player cards on the original 2002 economy.

New cards and original cards share one simulation pool (random legal 5-man
lineups, random 40-card decks of the original strategy cards), so their
values are on the same scale. Wizards' price curve (printed cost vs simulated
value, fitted on the originals) is then applied to the new cards.

usage: python scripts/price_players.py [games] [seed]
writes: data/new_players.csv, analysis/output/price_players.txt
"""
import csv
import multiprocessing as mp
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.cards import POSITIONS, load_cards  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.original_strategy import random_deck  # noqa: E402

ORIG = load_cards(ROOT / "data/original_2002_cards.csv")
NEW = load_cards(ROOT / "data/new_players_unpriced.csv")
ALL = ORIG + NEW
NO = len(ORIG)


def lineup(rng, taken):
    out = []
    for pos in rng.sample(POSITIONS, 5):
        options = [i for i, c in enumerate(ALL) if c.can_play(pos) and i not in taken]
        pick = rng.choice(options)
        taken.add(pick)
        out.append(pick)
    return out


def worker(args):
    seed, n = args
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        taken = set()
        a, b = lineup(rng, taken), lineup(rng, taken)
        g = Game(Team("A", [ALL[i] for i in a], random_deck(rng)), HeuristicBot(),
                 Team("B", [ALL[i] for i in b], random_deck(rng)), HeuristicBot(), rng=rng)
        r = g.play()
        rows.append((a, b, r.scores[0] - r.scores[1]))
    return rows


def fit_price_curve(value, cost):
    """Monotone convex-ish curve: quadratic least squares, then forced monotone and floored."""
    coef = np.polyfit(value, cost, 2)
    grid = np.linspace(value.min() - 15, value.max() + 15, 2001)
    curve = np.maximum.accumulate(np.polyval(coef, grid))
    return lambda v: np.interp(v, grid, curve), coef


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 120000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    procs = mp.cpu_count()
    with mp.Pool(procs) as pool:
        rows = [r for part in pool.map(worker, [(seed * 1000 + i, games // procs) for i in range(procs)])
                for r in part]
    X = np.zeros((len(rows), len(ALL)))
    y = np.zeros(len(rows))
    for k, (a, b, m) in enumerate(rows):
        X[k, a] += 1
        X[k, b] -= 1
        y[k] = m
    v = np.linalg.solve(X.T @ X + 30.0 * np.eye(len(ALL)), X.T @ y)
    v_orig, v_new = v[:NO], v[NO:]
    cost_orig = np.array([c.points for c in ORIG], float)
    price, coef = fit_price_curve(v_orig, cost_orig)
    r = np.corrcoef(price(v_orig), cost_orig)[0, 1]
    new_cost = np.maximum(10, np.round(price(v_new) / 10) * 10).astype(int)

    lines = [f"games={len(rows)}  originals: corr(curve, printed)={r:.3f}  curve coef={np.round(coef, 3)}",
             f"new cards: {len(NEW)}; cost range {new_cost.min()}-{new_cost.max()}; "
             f"800+: {sum(new_cost >= 800)}, 10-150: {sum(new_cost <= 150)}", ""]
    order = np.argsort(-v_new)
    for i in order:
        c = NEW[i]
        lines.append(f"{c.name[:24]:24} {c.team:4} {'/'.join(c.positions):9} S{c.speed:2d} P{c.power:2d} "
                     f"val {v_new[i]:+6.2f}  cost {new_cost[i]:5d}")
    (ROOT / "analysis/output/price_players.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:3]))

    src = list(csv.DictReader(open(ROOT / "data/new_players_unpriced.csv")))
    for rec, cost, val in zip(src, new_cost, v_new):
        rec["points"] = int(cost)
        rec["sim_value"] = round(float(val), 2)
    with open(ROOT / "data/new_players.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(src[0].keys()))
        w.writeheader()
        w.writerows(src)


if __name__ == "__main__":
    main()
