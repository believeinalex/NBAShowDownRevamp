"""Simulated cube drafts: 3 packs of 15, bots draft, build (8-man roster, 25-card deck),
then play a round robin. Reports lane win rates and card/player stats.

usage: python scripts/sim_draft.py [drafts] [drafters] [games_per_pair]
writes: analysis/output/sim_draft_<drafters>p.txt
"""
import multiprocessing as mp
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.cards import load_cards  # noqa: E402
from showdown.draft import DraftBot, build_team, load_power, make_packs, run_draft  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.new_strategy import LANES, cube_list  # noqa: E402
from showdown.teambuild import random_roster  # noqa: E402

PLAYERS = load_cards(ROOT / "data/cube_players.csv")
STRATEGY = cube_list()
POWER = load_power()


def practice_opponent(rng):
    return Team("practice", random_roster(PLAYERS, rng), rng.sample(STRATEGY, 25))


def one_draft(args):
    seed, drafters, games_per_pair = args
    rng = random.Random(seed)
    bots = [DraftBot(f"seat{i}", POWER, random.Random(rng.random()), commit=rng.choice([0.0, 0.5, 1.0, 2.0]))
            for i in range(drafters)]
    log = run_draft(bots, make_packs(PLAYERS, STRATEGY, drafters, rng))
    teams = []
    for bot in bots:
        try:
            teams.append(build_team(bot.name, bot.picks, practice_opponent, rng))
        except ValueError:
            teams.append(None)
    record = [[0, 0, 0] for _ in bots]  # wins, games, margin
    for i in range(drafters):
        for j in range(i + 1, drafters):
            if teams[i] is None or teams[j] is None:
                continue
            for _ in range(games_per_pair):
                res = Game(teams[i], HeuristicBot(), teams[j], HeuristicBot(), rng=random.Random(rng.random())).play()
                a, b = res.scores
                for k, (me, opp) in ((i, (a, b)), (j, (b, a))):
                    record[k][0] += me > opp
                    record[k][1] += 1
                    record[k][2] += me - opp
    seats = []
    for k, bot in enumerate(bots):
        t = teams[k]
        if t is None:
            seats.append(None)
            continue
        lanes = Counter(c.lane for c in t.deck if c.lane != "N").most_common(2)
        seats.append({
            "lane": lanes[0][0] if lanes else "N",
            "lane2": lanes[1][0] if len(lanes) > 1 else "-",
            "lane_share": (lanes[0][1] / len(t.deck)) if lanes else 0,
            "two_share": sum(n for _, n in lanes) / len(t.deck),
            "commit": bot.commit,
            "wins": record[k][0], "games": record[k][1], "margin": record[k][2],
            "deck": [c.name for c in t.deck], "roster": [p.name for p in t.roster],
            "roster_cost": sum(p.points for p in t.roster),
            "start_value": sum(sorted((p.sim_value for p in t.roster), reverse=True)[:5]),
            "cheap_starters": sum(p.points <= 250 for p in sorted(t.roster, key=lambda p: -p.sim_value)[:5]),
            "picks": [(n, x.name) for n, x in log[k]],
            "n_players": len(bot.players()), "n_cards": len(bot.cards()),
        })
    return seats


def main():
    drafts = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    drafters = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    gpp = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    with mp.Pool(mp.cpu_count()) as pool:
        results = pool.map(one_draft, [(7919 * i + drafters, drafters, gpp) for i in range(drafts)])
    seats = [s for d in results for s in d if s]
    failed = sum(1 for d in results for s in d if s is None)
    L = [f"{drafts} drafts x {drafters} drafters, {gpp} games per pair; {len(seats)} decks ({failed} failed to build)", ""]

    def wr(group):
        w = sum(s["wins"] for s in group)
        g = sum(s["games"] for s in group)
        m = sum(s["margin"] for s in group)
        return w / max(1, g), m / max(1, g), g

    L.append("== Primary lane (most non-neutral cards in deck)")
    L.append(f"{'lane':22} {'decks':>5} {'share':>6} {'win%':>6} {'±':>5} {'margin':>7}")
    for lane, name in LANES.items():
        grp = [s for s in seats if s["lane"] == lane]
        if not grp:
            L.append(f"{name:22} {0:5d}")
            continue
        w, m, g = wr(grp)
        se = (w * (1 - w) / max(1, g)) ** 0.5
        L.append(f"{name:22} {len(grp):5d} {np.mean([s['lane_share'] for s in grp]):6.2f} "
                 f"{100 * w:6.1f} {100 * 1.96 * se:5.1f} {m:7.2f}   starters' value "
                 f"{np.mean([s['start_value'] for s in grp]):6.1f}, cheap starters {np.mean([s['cheap_starters'] for s in grp]):.1f}")
    L.append("")
    L.append("== Lane pairs (primary/secondary), 6+ decks")
    pairs = defaultdict(list)
    for s in seats:
        pairs["".join(sorted(s["lane"] + s["lane2"].replace("-", "")))].append(s)
    for k, grp in sorted(pairs.items(), key=lambda kv: -wr(kv[1])[0]):
        if len(grp) >= 6:
            w, m, g = wr(grp)
            L.append(f"  {k:4} decks {len(grp):3d}  win% {100 * w:5.1f}  margin {m:6.2f}")
    L.append("")
    L.append("== Does committing pay? (share of deck from top two lanes)")
    for lo, hi in ((0, 0.45), (0.45, 0.6), (0.6, 0.75), (0.75, 1.01)):
        grp = [s for s in seats if lo <= s["two_share"] < hi]
        if grp:
            w, m, g = wr(grp)
            L.append(f"  two-lane share {lo:.2f}-{hi:.2f}: decks {len(grp):4d}  win% {100 * w:5.1f}  margin {m:6.2f}")
    for c in sorted({s["commit"] for s in seats}):
        grp = [s for s in seats if s["commit"] == c]
        w, m, g = wr(grp)
        L.append(f"  bot commit {c:.1f}: decks {len(grp):4d}  two-lane share {np.mean([s['two_share'] for s in grp]):.2f}"
                 f"  win% {100 * w:5.1f}  margin {m:6.2f}")
    L.append("")
    L.append("== Build sanity")
    L.append(f"players drafted: mean {np.mean([s['n_players'] for s in seats]):.1f} "
             f"min {min(s['n_players'] for s in seats)}; strategy drafted: mean "
             f"{np.mean([s['n_cards'] for s in seats]):.1f} min {min(s['n_cards'] for s in seats)}")
    L.append(f"deck size: mean {np.mean([len(s['deck']) for s in seats]):.1f} min {min(len(s['deck']) for s in seats)}; "
             f"roster cost mean {np.mean([s['roster_cost'] for s in seats]):.0f}")
    L.append("")

    # per-card stats
    ata = defaultdict(list)
    for s in seats:
        for n, name in s["picks"]:
            ata[name].append(n)
    deck_games = defaultdict(lambda: [0, 0])
    for s in seats:
        for name in set(s["deck"]) | set(s["roster"]):
            deck_games[name][0] += s["wins"]
            deck_games[name][1] += s["games"]
    strat_names = {c.name: c for c in STRATEGY}
    rows = []
    for name, picks in ata.items():
        w, g = deck_games.get(name, [0, 0])
        rows.append((name, np.mean(picks), len(picks), w / g if g else float("nan"), g))
    L.append("== Strategy cards: avg pick taken (ATA), times drafted, win% of decks playing it (min 30 games)")
    L.append(f"{'card':32} {'lane':4} {'rar':3} {'ATA':>5} {'n':>4} {'win%':>6}")
    srows = sorted([r for r in rows if r[0] in strat_names], key=lambda r: r[1])
    for name, a, n, w, g in srows:
        c = strat_names[name]
        L.append(f"{name[:32]:32} {c.lane:4} {c.rarity:3} {a:5.1f} {n:4d} " +
                 (f"{100 * w:6.1f}" if g >= 30 else "     -"))
    L.append("")
    L.append("== Players: ATA, win% of rosters including him (min 30 games)")
    cost = {p.name: p for p in PLAYERS}
    prows = sorted([r for r in rows if r[0] in cost], key=lambda r: r[1])
    for name, a, n, w, g in prows:
        p = cost[name]
        L.append(f"{name[:26]:26} {p.points:5d} {'/'.join(p.keywords):10} {a:5.1f} {n:4d} " +
                 (f"{100 * w:6.1f}" if g >= 30 else "     -"))
    out = "\n".join(L) + "\n"
    (ROOT / f"analysis/output/sim_draft_{drafters}p.txt").write_text(out)
    print("\n".join(L[:45]))


if __name__ == "__main__":
    main()
