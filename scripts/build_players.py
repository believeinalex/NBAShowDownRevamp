"""Turn the NBA projection sheet into Showdown player cards (unpriced).

Method: distribution matching against the original 2002 cards, so the new
set "feels" like the old one without hand-tuning constants.

1. Reference pool = top 228 players by projected total minutes (the 2002 set had 228).
2. Per-player rates: per-game, scaled up for low-minute players (every starter
   rolls every quarter, so a bench player's card reflects his on-court rate).
3. Each target (EV PTS/AST/REB per quarter at bonus 0, Speed, Power) is set by
   mapping the player's rank in the pool onto the original cards' distribution.
   Speed/Power have a deliberately scarce 15-17 tier for the top ~3%.
4. A chart is fitted from the nearest original chart's row structure, adjusting
   integer row values to hit the targets with monotone rows.
5. 3PT bonus from 3PM rate; Shot Line from shooting efficiency.

usage: python scripts/build_players.py
writes: data/new_players_unpriced.csv, analysis/output/build_players_report.txt
"""
from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.cards import POSITIONS, Row, load_cards  # noqa: E402

SHEET = ROOT / "data/nba_source_sheet.csv"
ORIG = load_cards(ROOT / "data/original_2002_cards.csv")
POOL_SIZE = 228
MIN_GP = 10
DEFENSE_BUMPS = ROOT / "data/defense_bumps.csv"
BUMP_CAP = 14  # a bump can't lift a stat past this (keeps the 15+ tier scarce)
MIN_FACTOR_REF = 28.0  # minutes a "starter-equivalent" card represents
MAX_MIN_FACTOR = 1.6
ELITE_FRACTION = 0.03  # top share of the pool that may exceed the originals' range in Speed/Power


# ------------------------------------------------------------------ sheet
def parse_ratio(text: str) -> tuple[float, float, float]:
    m = re.match(r"\s*([\d.]+)\(([\d.]+)/([\d.]+)\)", text or "")
    if not m:
        return 0.0, 0.0, 0.0
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def load_sheet():
    players = []
    for r in csv.DictReader(open(SHEET)):
        if not r["POS"]:
            continue
        gp, mpg = float(r["GP"]), float(r["MPG"])
        if gp <= 0 or mpg <= 0:
            continue
        fg, fgm, fga = parse_ratio(r["FG%"])
        ft, ftm, fta = parse_ratio(r["FT%"])
        tpm = float(r["3:00 PM"] or 0)  # the sheet's "3PM" header was auto-formatted as a time
        per_game = {k: float(r[k] or 0) / gp for k in ("PTS", "TREB", "AST", "STL", "BLK")}
        per_game["3PM"] = tpm / gp
        factor = min(MAX_MIN_FACTOR, max(1.0, MIN_FACTOR_REF / mpg))
        players.append({
            "name": r["PLAYER"].strip(), "team": r["TEAM"], "positions": positions(r["POS"]),
            "gp": gp, "mpg": mpg, "minutes": gp * mpg, "fantasy": float(r["TOTAL"] or 0),
            "fg": fg, "fga_g": fga / gp, "ft": ft, "fta_g": fta / gp,
            "rate": {k: v * factor for k, v in per_game.items()},
            "per_game": per_game,
        })
    return players


def positions(text: str) -> tuple[str, ...]:
    pos = tuple(p.strip() for p in text.split(",") if p.strip() in POSITIONS)
    return tuple(p for p in POSITIONS if p in pos)  # canonical order


# ------------------------------------------------------------------ originals
def ev(rows, bonus=0):
    tot = np.zeros(3)
    for n in range(1, 21):
        t = max(1, n + bonus)
        for r in rows:
            if r.lo <= t <= r.hi:
                tot += (r.pts, r.ast, r.reb)
                break
    return tot / 20


ORIG_EV = np.array([ev(c.rows) for c in ORIG])
ORIG_SPEED = np.array([c.speed for c in ORIG], float)
ORIG_POWER = np.array([c.power for c in ORIG], float)


def quantile_map(values: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Map each value's rank (0..1) onto the reference distribution."""
    ranks = (np.argsort(np.argsort(values)) + 0.5) / len(values)
    return np.quantile(reference, ranks, method="linear")


def zscore(x):
    x = np.asarray(x, float)
    return (x - x.mean()) / (x.std() or 1)


# ------------------------------------------------------------------ chart fitting
def fit_column(template_rows, template_vals, target, bonus=0, floor=0):
    """Integer, non-decreasing row values near target EV, shaped like the template."""
    n = len(template_rows)
    widths = []
    for i, r in enumerate(template_rows):
        lo, hi = r.lo, (r.hi if r.hi != 999 else 10 ** 6)
        widths.append(sum(1 for k in range(1, 21) if lo <= max(1, k + bonus) <= hi) / 20)
    widths = np.array(widths)
    base = np.array(template_vals, float)
    base_ev = float(widths @ base)
    k = target / base_ev if base_ev > 0 else 0.0
    vals = np.maximum(0, np.round(base * k)).astype(int)
    if base_ev == 0 and target > 0:
        vals = np.zeros(n, int)
        vals[-1] = 1
    vals[0] = max(vals[0], floor)
    vals = np.maximum.accumulate(vals)

    def err(v):
        return abs(float(widths @ v) - target)

    for _ in range(60):
        cur = err(vals)
        if cur < 0.04:
            break
        best, best_e = None, cur
        for i in range(n):
            for d in (-1, 1):
                v = vals.copy()
                v[i] += d
                if v[i] < 0 or v[0] < floor or any(v[j] > v[j + 1] for j in range(n - 1)):
                    continue
                e = err(v)
                if e < best_e - 1e-9:
                    best, best_e = v, e
        if best is None:
            break
        vals = best
    return [int(x) for x in vals]


STAR_FRACTION = 8 / 50  # share of 5-row (star) charts in the original sample


def nearest_template(target_ev, star: bool):
    scale = ORIG_EV.std(axis=0) + 1e-9
    d = (((ORIG_EV - target_ev) / scale) ** 2 * np.array([2.0, 1.0, 1.0])).sum(axis=1)
    allowed = np.array([(len(c.rows) == 5) == star for c in ORIG])
    d[~allowed] = np.inf
    return ORIG[int(np.argmin(d))]


def build_chart(target_ev, star: bool):
    tmpl = nearest_template(target_ev, star)
    rows = tmpl.rows
    pts = fit_column(rows, [r.pts for r in rows], target_ev[0], floor=1 if star else 0)  # stars never blank
    ast = fit_column(rows, [r.ast for r in rows], target_ev[1])
    reb = fit_column(rows, [r.reb for r in rows], target_ev[2])
    new_rows = tuple(Row(r.lo, r.hi, p, a, b) for r, p, a, b in zip(rows, pts, ast, reb))
    return new_rows, tmpl.name


def chart_str(rows):
    parts = []
    for r in rows:
        rng = f"{r.lo}+" if r.hi == 999 else f"{r.lo}-{r.hi}"
        parts.append(f"{rng}:{r.pts}/{r.ast}/{r.reb}")
    return "|".join(parts)


# ------------------------------------------------------------------ main
def main():
    players = [p for p in load_sheet() if p["gp"] >= MIN_GP]
    # rank by minutes per game (role), not total minutes, so injury-shortened projections don't drop stars
    players.sort(key=lambda p: -p["mpg"])
    pool = players[:POOL_SIZE]

    rate = lambda k: np.array([p["rate"][k] for p in pool])  # noqa: E731
    pts, reb, ast = rate("PTS"), rate("TREB"), rate("AST")
    stl, blk, tpm = rate("STL"), rate("BLK"), rate("3PM")
    has = lambda pos: np.array([any(x in p["positions"] for x in pos) for p in pool], float)  # noqa: E731
    guard, big = has(("PG", "SG")), has(("C",))
    fg = np.array([p["fg"] for p in pool])
    # per-game value (healthy-player quality), not season totals: injuries shouldn't demote stars
    quality = zscore(1.0 * zscore(pts) + 0.5 * zscore(reb) + 0.6 * zscore(ast) + 0.3 * zscore(stl)
                     + 0.3 * zscore(blk) + 0.3 * zscore(tpm))

    # chart targets: rank-matched to the original cards' EV at bonus 0
    t_pts = quantile_map(pts, ORIG_EV[:, 0])
    t_ast = quantile_map(ast, ORIG_EV[:, 1])
    t_reb = quantile_map(reb, ORIG_EV[:, 2])

    # Speed: quickness, playmaking, perimeter D, outside shooting. Power: size, boards, rim D, inside finishing.
    # (assists only count toward Speed for non-centers: a passing big isn't quick)
    speed_raw = (1.0 * zscore(ast) * (1 - 0.8 * big) + 0.7 * zscore(stl) + 0.6 * zscore(tpm) + 0.6 * guard - 0.6 * big
                 + 0.6 * zscore(pts) + 0.4 * quality)
    power_raw = (1.0 * zscore(reb) + 0.7 * zscore(blk) + 0.4 * zscore(fg) + 0.6 * big - 0.5 * guard
                 + 0.6 * zscore(pts) + 0.4 * quality)

    def stat_map(raw, ref):
        mapped = quantile_map(raw, ref)
        ranks = (np.argsort(np.argsort(raw)) + 0.5) / len(raw)
        elite = ranks > 1 - ELITE_FRACTION
        # top ~3%: stretch from the originals' 97th percentile to 17
        lo = np.quantile(ref, 1 - ELITE_FRACTION)
        frac = (ranks[elite] - (1 - ELITE_FRACTION)) / ELITE_FRACTION
        mapped[elite] = lo + frac * (17.4 - lo)
        return np.clip(np.round(mapped), 2, 17).astype(int)

    speed = stat_map(speed_raw, ORIG_SPEED)
    power = stat_map(power_raw, ORIG_POWER)

    # hand-curated defensive reputation (the sheet has no defensive metric beyond STL/BLK)
    bumps = {r["name"]: (int(r["speed"] or 0), int(r["power"] or 0)) for r in csv.DictReader(open(DEFENSE_BUMPS))}
    names = [p["name"] for p in pool]
    missing = sorted(set(bumps) - set(names))
    if missing:
        print("defense bumps not in pool:", ", ".join(missing))
    bumped = []
    for i, n in enumerate(names):
        if n in bumps:
            ds, dp = bumps[n]
            new_s = min(max(int(speed[i]), BUMP_CAP), int(speed[i]) + ds)
            new_p = min(max(int(power[i]), BUMP_CAP), int(power[i]) + dp)
            bumped.append(f"{n}: S{speed[i]}->{new_s} P{power[i]}->{new_p}")
            speed[i], power[i] = new_s, new_p

    # 3PT bonus: 3PM rate tiers (originals: blank or +1..+6)
    def three_bonus(x):
        for cut, b in ((3.4, 5), (2.7, 4), (2.1, 3), (1.5, 2), (0.9, 1)):
            if x >= cut:
                return b
        return 0

    # shooting skill for the Shot Line: FT% (touch) + FG% relative to position
    shoot = zscore(np.array([p["ft"] for p in pool])) + 0.5 * zscore(fg - 0.06 * big)

    star_cut = np.quantile(quality, 1 - STAR_FRACTION)
    out_rows, report = [], []
    for i, p in enumerate(pool):
        target = np.array([t_pts[i], t_ast[i], t_reb[i]])
        rows, tmpl = build_chart(target, bool(quality[i] >= star_cut))
        got = ev(rows)
        # Shot Line between 14 (great shooter) and 19 (poor), but never above the top row's start
        line = int(round(16.5 - 1.5 * shoot[i]))
        line = max(14, min(19, line, rows[-1].lo))
        out_rows.append({
            "num": i + 1, "name": p["name"], "team": p["team"], "positions": "/".join(p["positions"]),
            "points": "", "speed": int(speed[i]), "power": int(power[i]),
            "three_pt": three_bonus(p["rate"]["3PM"]) or "", "chart": chart_str(rows), "shot_line": line,
        })
        report.append(f"{p['name'][:24]:24} {p['team']:4} {'/'.join(p['positions']):9} mpg {p['mpg']:4.1f} "
                      f"S{speed[i]:2d} P{power[i]:2d} 3pt{three_bonus(p['rate']['3PM']):2d} line {line} | "
                      f"target {target[0]:.2f}/{target[1]:.2f}/{target[2]:.2f} got {got[0]:.2f}/{got[1]:.2f}/"
                      f"{got[2]:.2f} | tmpl {tmpl} | {chart_str(rows)}")

    with open(ROOT / "data/new_players_unpriced.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    (ROOT / "analysis/output").mkdir(parents=True, exist_ok=True)
    (ROOT / "analysis/output/build_players_report.txt").write_text("\n".join(report) + "\n")
    errs = [abs(ev(load_rows(r["chart"]))[0] - t_pts[i]) for i, r in enumerate(out_rows)]
    print(f"defense bumps applied: {len(bumped)}")
    print(f"{len(out_rows)} cards; mean |EV pts error| {np.mean(errs):.3f}; "
          f"Speed 15+: {sum(speed >= 15)}, Power 15+: {sum(power >= 15)}")


def load_rows(chart):
    from showdown.cards import parse_chart
    return parse_chart(chart)


if __name__ == "__main__":
    main()
