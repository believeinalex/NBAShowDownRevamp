"""Pick the player cube: 116 players from data/new_players.csv.

v2 (after playtest round 1 found marquee stars missing):
  * every player costing 600+ (stars and quality starters: the players people want to draft)
  * keyword players up to PER_KEYWORD each, preferring the best value for their cost
  * at least 24 C-eligible and 24 PG-eligible players
  * the rest: best value for cost among cheaper players (role players worth rostering)
  * non-core picks are split half cheap (<= 300), half 300-600, so rosters can fit the cap
"Value for cost" = sim_value minus the value a linear fit predicts for that cost.
usage: python scripts/curate_cube.py [size]   writes data/cube_players.csv
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 116
PER_KEYWORD = 16
CORE = 600
CHEAP = 300
WORDS = ("Sniper", "Bruiser", "Stopper", "Microwave")


def main():
    rows = list(csv.DictReader(open(ROOT / "data/new_players.csv")))
    cost = np.array([int(r["points"]) for r in rows], float)
    val = np.array([float(r["sim_value"]) for r in rows])
    slope, icept = np.polyfit(cost, val, 1)
    for r, c, v in zip(rows, cost, val):
        r["_resid"] = v - (slope * c + icept)

    def kw(r):
        return r["keywords"].split("/") if r["keywords"] else []

    chosen = {r["name"]: r for r in rows if int(r["points"]) >= CORE}

    def add_best(pool, n):
        """Best value for cost, half from cheap players (<= CHEAP) and half from the rest."""
        n = max(0, n)
        cheap = sorted([r for r in pool if int(r["points"]) <= CHEAP], key=lambda r: -r["_resid"])
        mid = sorted([r for r in pool if int(r["points"]) > CHEAP], key=lambda r: -r["_resid"])
        k = min(len(cheap), (n + 1) // 2)
        picks = cheap[:k] + mid[:n - k]
        picks += [r for r in cheap[k:] + mid[n - k:]][:n - len(picks)]
        for r in picks:
            chosen[r["name"]] = r

    for word in WORDS:
        have = sum(word in kw(r) for r in chosen.values())
        add_best([r for r in rows if word in kw(r) and r["name"] not in chosen], PER_KEYWORD - have)

    def count(pos):
        return sum(pos in r["positions"].split("/") for r in chosen.values())

    for pos in ("C", "PG"):
        add_best([r for r in rows if pos in r["positions"].split("/") and r["name"] not in chosen], 24 - count(pos))
    add_best([r for r in rows if r["name"] not in chosen], SIZE - len(chosen))
    out = sorted(chosen.values(), key=lambda r: int(r["num"]))
    fields = [k for k in rows[0] if not k.startswith("_")]
    with open(ROOT / "data/cube_players.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    costs = np.array([int(r["points"]) for r in out])
    print(f"{len(out)} players; keyworded {sum(bool(r['keywords']) for r in out)}; "
          f"C {count('C')} PG {count('PG')}; cost pct10/25/50/75/90 {np.percentile(costs, [10, 25, 50, 75, 90])}")
    for word in WORDS:
        print(word, sum(word in kw(r) for r in out))
    print("cost <= 250:", int((costs <= 250).sum()), " 600+:", int((costs >= CORE).sum()))


if __name__ == "__main__":
    main()
