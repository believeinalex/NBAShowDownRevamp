"""Assign archetype keywords to new player cards (one per player, about a third of the pool).

Rules (in priority order):
  Stopper   - on data/defense_bumps.csv with a total bump of 2+
  Sniper    - 3PT bonus 4+ with Shot Line 15 or better, or 3PT bonus 5
  Bruiser   - Power 12+ and a top-quartile rebounding chart
  Microwave - instant-offense scorer: under 30 MPG with a top-half scoring rate for his minutes

Idempotent: rewrites the `keywords` column of data/new_players.csv in place.
usage: python scripts/assign_keywords.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.cards import parse_chart  # noqa: E402


def ev(chart):
    rows = parse_chart(chart)
    tot = np.zeros(3)
    for n in range(1, 21):
        for r in rows:
            if r.lo <= n <= r.hi:
                tot += (r.pts, r.ast, r.reb)
                break
    return tot / 20


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/new_players.csv"
    rows = list(csv.DictReader(open(path)))
    sheet = {r["PLAYER"].strip(): r for r in csv.DictReader(open(ROOT / "data/nba_source_sheet.csv"))}
    bumps = {r["name"]: int(r["speed"] or 0) + int(r["power"] or 0)
             for r in csv.DictReader(open(ROOT / "data/defense_bumps.csv"))}
    evs = np.array([ev(r["chart"]) for r in rows])
    reb_cut = np.quantile(evs[:, 2], 0.75)
    pts_per_min = np.array([evs[i, 0] / max(1.0, float(sheet[r["name"]]["MPG"])) for i, r in enumerate(rows)])
    mw_cut = np.quantile(pts_per_min, 0.5)

    counts = {}
    for i, r in enumerate(rows):
        three = int(r["three_pt"] or 0)
        line = int(r["shot_line"])
        mpg = float(sheet[r["name"]]["MPG"])
        k = ""
        if bumps.get(r["name"], 0) >= 2:
            k = "Stopper"
        elif three >= 5 or (three >= 4 and line <= 15):
            k = "Sniper"
        elif int(r["power"]) >= 12 and evs[i, 2] >= reb_cut:
            k = "Bruiser"
        elif mpg < 30 and pts_per_min[i] >= mw_cut:
            k = "Microwave"
        r["keywords"] = k
        counts[k] = counts.get(k, 0) + 1

    fields = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    total = sum(v for k, v in counts.items() if k)
    print(f"keywords: {total}/{len(rows)} players  " + "  ".join(f"{k}={v}" for k, v in sorted(counts.items()) if k))
    for k in ("Stopper", "Sniper", "Bruiser", "Microwave"):
        names = [r["name"] for r in rows if r["keywords"] == k]
        print(f"  {k}: {', '.join(names[:12])}{' ...' if len(names) > 12 else ''}")


if __name__ == "__main__":
    main()
