"""First-pass power-curve analysis of original 2002 NBA Showdown player cards.

Expected per-quarter output = average over d20 rolls (+ a flat matchup bonus B)
of the chart row hit. Then regress Point Value on the expected outputs/stats.
"""
import csv, sys
import numpy as np

PATH = sys.argv[1] if len(sys.argv) > 1 else "data/original_2002_cards.csv"

def parse_chart(s):
    rows = []
    for part in s.split("|"):
        rng, vals = part.split(":")
        p, a, r = (int(x) for x in vals.split("/"))
        if rng.endswith("+"):
            lo, hi = int(rng[:-1]), 999
        else:
            lo, hi = (int(x) for x in rng.split("-"))
        rows.append((lo, hi, p, a, r))
    return rows

def lookup(rows, total):
    total = max(1, total)
    for lo, hi, p, a, r in rows:
        if lo <= total <= hi:
            return p, a, r
    raise ValueError(f"no row for {total}: {rows}")

def ev(rows, bonus):
    out = np.zeros(3)
    for d in range(1, 21):
        out += lookup(rows, d + bonus)
    return out / 20

cards = list(csv.DictReader(open(PATH)))
for c in cards:
    c["rows"] = parse_chart(c["chart"])
    c["pts"] = int(c["points"]); c["spd"] = int(c["speed"]); c["pow"] = int(c["power"])
    c["best"] = max(c["spd"], c["pow"])
    # matchup bonus vs a "league average" defender (mean of sample speed/power)
cards_spd = np.mean([c["spd"] for c in cards]); cards_pow = np.mean([c["pow"] for c in cards])
for c in cards:
    c["B"] = max(0, c["spd"] - round(cards_spd), c["pow"] - round(cards_pow))
    c["ev0"] = ev(c["rows"], 0)
    c["evB"] = ev(c["rows"], c["B"])
    c["top"] = max(r[2] for r in c["rows"])

print(f"avg defender: speed {cards_spd:.1f} power {cards_pow:.1f}\n")
print(f"{'name':22} {'cost':>5} {'spd':>3} {'pow':>3} {'3pt':>3} {'B':>2} | {'PTS0':>5} {'AST0':>5} {'REB0':>5} | {'PTSB':>5} {'ASTB':>5} {'REBB':>5}")
for c in sorted(cards, key=lambda c: -c["pts"]):
    e0, eb = c["ev0"], c["evB"]
    print(f"{c['name'][:22]:22} {c['pts']:5} {c['spd']:3} {c['pow']:3} {c['three_pt'] or '-':>3} {c['B']:2} | "
          f"{e0[0]:5.2f} {e0[1]:5.2f} {e0[2]:5.2f} | {eb[0]:5.2f} {eb[1]:5.2f} {eb[2]:5.2f}")

y = np.array([c["pts"] for c in cards], float)
def fit(name, cols):
    X = np.column_stack([np.ones(len(cards))] + cols)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    rmse = np.sqrt(((y - pred) ** 2).mean())
    print(f"\n{name}: R2={r2:.3f} RMSE={rmse:.0f}")
    print("  coef:", np.round(coef, 1))
    return pred

ev0 = np.array([c["ev0"] for c in cards]); evB = np.array([c["evB"] for c in cards])
fit("cost ~ EV PTS (no bonus)", [ev0[:, 0]])
fit("cost ~ EV PTS/AST/REB (no bonus)", [ev0[:, 0], ev0[:, 1], ev0[:, 2]])
fit("cost ~ EV PTS/AST/REB (with matchup bonus)", [evB[:, 0], evB[:, 1], evB[:, 2]])
pred = fit("cost ~ EV PTS/AST/REB (no bonus) + best stat", [ev0[:, 0], ev0[:, 1], ev0[:, 2], np.array([c['best'] for c in cards], float)])
print("\nresiduals (actual - predicted), last model:")
for c, p in sorted(zip(cards, pred), key=lambda t: t[0]["pts"] - t[1]):
    print(f"  {c['name'][:22]:22} {c['pts']:5}  pred {p:6.0f}  resid {c['pts']-p:+5.0f}")

# --- convex (star premium) model: cost ~ a + b*V + c*V^2, V = single value index
print("\n=== convex fit: V = PTS + wA*AST + wR*REB (with matchup bonus) ===")
best = None
for wA in np.arange(0, 2.01, 0.25):
    for wR in np.arange(0, 2.01, 0.25):
        V = evB[:, 0] + wA * evB[:, 1] + wR * evB[:, 2]
        X = np.column_stack([np.ones(len(V)), V, V ** 2])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ coef
        r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        if best is None or r2 > best[0]:
            best = (r2, wA, wR, coef, pred, V)
r2, wA, wR, coef, pred, V = best
print(f"best weights AST={wA} REB={wR}  R2={r2:.3f} RMSE={np.sqrt(((y-pred)**2).mean()):.0f}  coef={np.round(coef,1)}")
for c, p, v in sorted(zip(cards, pred, V), key=lambda t: -t[0]["pts"]):
    print(f"  {c['name'][:22]:22} V={v:5.2f} cost {c['pts']:5} pred {p:6.0f} resid {c['pts']-p:+5.0f}")
