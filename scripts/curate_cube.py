"""Pick the player cube: ~116 players from data/new_players.csv.

Rules (first pass, meant to be hand-edited):
  * every player costing 900+ (superstars drive the Heliocentric lane)
  * 12 per keyword (Sniper/Bruiser/Stopper/Microwave), spread evenly across cost
  * the rest without a keyword, spread evenly across cost
  * at least 3 C-eligible and 3 PG-eligible players per drafter
usage: python scripts/curate_cube.py [size]   writes data/cube_players.csv
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 116
PER_KEYWORD = 12
STAR = 900


def spread(rows, n):
    rows = sorted(rows, key=lambda r: int(r["points"]))
    if n >= len(rows):
        return rows
    idx = np.unique(np.round(np.linspace(0, len(rows) - 1, n)).astype(int))
    return [rows[i] for i in idx]


def main():
    rows = list(csv.DictReader(open(ROOT / "data/new_players.csv")))
    chosen = {r["name"]: r for r in rows if int(r["points"]) >= STAR}
    for word in ("Sniper", "Bruiser", "Stopper", "Microwave"):
        have = sum(word in r["keywords"].split("/") for r in chosen.values())
        pool = [r for r in rows if word in r["keywords"].split("/") and r["name"] not in chosen]
        for r in spread(pool, max(0, PER_KEYWORD - have)):
            chosen[r["name"]] = r

    def count(pos):
        return sum(pos in r["positions"].split("/") for r in chosen.values())

    for pos in ("C", "PG"):
        pool = [r for r in rows if pos in r["positions"].split("/") and not r["keywords"] and r["name"] not in chosen]
        for r in spread(pool, max(0, 24 - count(pos))):
            chosen[r["name"]] = r
    rest = [r for r in rows if not r["keywords"] and r["name"] not in chosen]
    for r in spread(rest, SIZE - len(chosen)):
        chosen[r["name"]] = r
    out = sorted(chosen.values(), key=lambda r: int(r["num"]))
    with open(ROOT / "data/cube_players.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(out)
    costs = np.array([int(r["points"]) for r in out])
    print(f"{len(out)} players; keyworded {sum(bool(r['keywords']) for r in out)}; "
          f"C {count('C')} PG {count('PG')}; cost quartiles {np.percentile(costs, [10, 25, 50, 75, 90])}")
    for word in ("Sniper", "Bruiser", "Stopper", "Microwave"):
        print(word, sum(word in r["keywords"] for r in out))
    print("cost <= 250:", int((costs <= 250).sum()), " 900+:", int((costs >= 900).sum()))


if __name__ == "__main__":
    main()
