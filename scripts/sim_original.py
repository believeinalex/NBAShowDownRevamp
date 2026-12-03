"""Joint value of original players AND strategy cards, with cards in play.

Each game: two random legal 5-man lineups and two random 40-card decks
(max 4 copies). Ridge regression of final margin on
  +1/-1 player indicators  and  (copies in A's deck - copies in B's deck).

usage: python scripts/sim_original.py [games] [seed]
"""
import multiprocessing as mp
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.cards import POSITIONS, load_cards  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.original_strategy import ORIGINAL_CARDS, random_deck  # noqa: E402
from showdown.rules import Rules  # noqa: E402

PLAYERS = load_cards(ROOT / "data/original_2002_cards.csv")
P_IDX = {c.name: i for i, c in enumerate(PLAYERS)}
S_IDX = {c.name: i for i, c in enumerate(ORIGINAL_CARDS)}
NP, NS = len(PLAYERS), len(ORIGINAL_CARDS)


def random_lineup(rng, taken):
    lineup = []
    for pos in rng.sample(POSITIONS, 5):
        pick = rng.choice([c for c in PLAYERS if c.can_play(pos) and c.name not in taken])
        taken.add(pick.name)
        lineup.append(pick)
    return lineup


def worker(args):
    seed, n = args
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        taken = set()
        a, b = random_lineup(rng, taken), random_lineup(rng, taken)
        da, db = random_deck(rng, 40), random_deck(rng, 40)
        r = Game(Team("A", a, da), HeuristicBot(), Team("B", b, db), HeuristicBot(), rules=Rules(), rng=rng).play()
        out.append(([P_IDX[c.name] for c in a], [P_IDX[c.name] for c in b],
                    Counter(c.name for c in da), Counter(c.name for c in db),
                    r.scores[0] - r.scores[1], Counter(r.cards_played[0]) + Counter(r.cards_played[1])))
    return out


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 40000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    procs = mp.cpu_count()
    with mp.Pool(procs) as pool:
        rows = [r for part in pool.map(worker, [(seed * 1000 + i, games // procs) for i in range(procs)]) for r in part]

    X = np.zeros((len(rows), NP + NS))
    y = np.zeros(len(rows))
    plays, copies = Counter(), Counter()
    for k, (a, b, ca, cb, margin, played) in enumerate(rows):
        X[k, a] += 1
        X[k, b] -= 1
        for name, n in ca.items():
            X[k, NP + S_IDX[name]] += n
            copies[name] += n
        for name, n in cb.items():
            X[k, NP + S_IDX[name]] -= n
            copies[name] += n
        y[k] = margin
        plays.update(played)
    lam = 50.0
    coef = np.linalg.solve(X.T @ X + lam * np.eye(NP + NS), X.T @ y)
    pv, sv = coef[:NP], coef[NP:]
    cost = np.array([c.points for c in PLAYERS], float)
    r = np.corrcoef(pv, cost)[0, 1]
    slope, icpt = np.polyfit(pv, cost, 1)

    print(f"games={len(rows)}  margin sd={y.std():.1f}")
    print(f"\nPLAYERS (with strategy cards): corr(value, cost)={r:.3f} R2={r*r:.3f}; "
          f"cost ≈ {icpt:.0f} + {slope:.1f} × value")
    print(f"{'player':22} {'cost':>5} {'val/g':>6} {'fair':>5} {'diff':>5}")
    for i in np.argsort(-pv):
        fair = icpt + slope * pv[i]
        print(f"{PLAYERS[i].name[:22]:22} {int(cost[i]):5} {pv[i]:+6.2f} {fair:5.0f} {int(cost[i]-fair):+5d}")

    print("\nSTRATEGY CARDS: margin per extra copy in a 40-card deck; per card drawn (≈ /0.4); "
          "and how often a copy in the deck gets played")
    print(f"{'card':28} {'type':7} {'/copy':>6} {'/drawn':>6} {'play%':>6}")
    for i in np.argsort(-sv):
        c = ORIGINAL_CARDS[i]
        rate = plays[c.name] / max(1, copies[c.name])
        print(f"{c.num} {c.name[:24]:24} {c.kind[:7]:7} {sv[i]:+6.2f} {sv[i]/0.4:+6.2f} {rate:6.0%}")


if __name__ == "__main__":
    main()
