"""Lane gauntlet: forced-lane teams from the cube play a big round robin.

Each team mimics a drafter who forced one lane:
  * players: a 15-player draft pool from the cube, tilted toward the lane (keyword players,
    a star for Heliocentric, role players for Deep Bench), then the best lane-leaning legal roster;
  * deck: a 32-card pool from the cube's strategy cards, tilted toward the lane, then the
    25 strongest by measured card power (in-lane power for lane cards).
"G" teams are lane-agnostic (good stuff) baselines.

Reports the lane matrix, game-flow stats (card usage, empty hands, rebounds, assists, markers),
and per-card play rates (how often a drawn card is ever played).

usage: python scripts/sim_lanes.py [teams_per_lane] [games_per_pair_of_teams] [tag]
writes: analysis/output/sim_lanes[_tag].txt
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
from showdown.draft import LANE_KEYWORD, build_roster, load_power  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.new_strategy import LANES, NEW_CARDS, cube_list  # noqa: E402

PLAYERS = load_cards(ROOT / "data/cube_players.csv")
STRATEGY = cube_list()
POWER = load_power()
CARD = {c.name: c for c in NEW_CARDS}
LANE_SET = [l for l in LANES if l != "N"] + ["G"]
NAMES = dict(LANES, G="Good stuff")


def player_pool(lane, rng, n=15):
    if lane == "H":
        star = rng.choice([p for p in PLAYERS if p.points >= 1100])
        rest = [p for p in PLAYERS if p is not star]
        w = [1.6 if p.points <= 400 else 1.0 for p in rest]
        return [star] + weighted_sample(rest, w, n - 1, rng)
    if lane in LANE_KEYWORD:
        word = LANE_KEYWORD[lane]
        # Microwave players are cheap bench scorers and most Heat Check cards work on anyone,
        # so a Heat Check drafter only leans toward them (the playtest M drafter started stars)
        w = [(2.0 if lane == "M" else 4.0) if word in p.keywords else 1.0 for p in PLAYERS]
    elif lane == "E":  # one go-to scorer and a cheap supporting cast (the playtest E drafter's plan)
        star = rng.choice([p for p in PLAYERS if p.points >= 900])
        rest = [p for p in PLAYERS if p is not star]
        return [star] + weighted_sample(rest, [1.6 if p.points <= 450 else 1.0 for p in rest], n - 1, rng)
    else:
        w = [1.0] * len(PLAYERS)
    return weighted_sample(PLAYERS, w, n, rng)


def weighted_sample(items, weights, k, rng):
    items, weights = list(items), list(weights)
    out = []
    for _ in range(min(k, len(items))):
        i = rng.choices(range(len(items)), weights=weights)[0]
        out.append(items.pop(i))
        weights.pop(i)
    return out


def card_power(c, lane):
    pin, poff = POWER.get(c.num, (1.0, 1.0))
    return pin if (c.lane == lane or c.lane == "N") else poff


def make_deck(lane, rng, pool_size=32, size=25):
    w = [5.0 if c.lane == lane else 2.0 if c.lane == "N" else 1.0 for c in STRATEGY]
    if lane == "G":
        w = [1.0] * len(STRATEGY)
    pool = weighted_sample(STRATEGY, w, pool_size, rng)
    pool.sort(key=lambda c: -(card_power(c, lane) + rng.gauss(0, 0.2)))
    return pool[:size]


def make_team(lane, seed):
    rng = random.Random(seed)
    for _ in range(20):
        try:
            roster = build_roster(player_pool(lane, rng), size=9,
                                  lane=None if lane == "G" else lane, weight=0 if lane in "GM" else 8.0)
            break
        except ValueError:
            continue
    return Team(f"{lane}{seed}", roster, make_deck(lane, rng))


TEAMS = {}  # filled in main before the pool forks (cards aren't picklable)


def play(args):
    la, i, lb, j, games, seed = args
    ta, tb = TEAMS[la][i], TEAMS[lb][j]
    rng = random.Random(seed)
    out = []
    for g in range(games):
        if g % 2:
            res = Game(tb, HeuristicBot(), ta, HeuristicBot(), rng=random.Random(rng.random())).play()
            res_sides = ((lb, 0), (la, 1))
        else:
            res = Game(ta, HeuristicBot(), tb, HeuristicBot(), rng=random.Random(rng.random())).play()
            res_sides = ((la, 0), (lb, 1))
        rec = {}
        for lane, i in res_sides:
            rec[i] = {"lane": lane, "score": res.scores[i], "opp_score": res.scores[1 - i],
                      "opp_lane": res_sides[1 - i][0] if res_sides[0][1] == i else res_sides[0][0],
                      "played": res.cards_played[i], "drawn": res.cards_drawn[i], "stats": res.stats[i]}
        rec[0]["opp_lane"], rec[1]["opp_lane"] = rec[1]["lane"], rec[0]["lane"]
        out.append((rec[0], rec[1]))
    return out


def main():
    per_lane = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    tag = sys.argv[3] if len(sys.argv) > 3 else ""
    teams = TEAMS
    teams.update({l: [make_team(l, 7919 * k + i) for i in range(per_lane)] for k, l in enumerate(LANE_SET)})
    jobs, seed = [], 0
    for ia, la in enumerate(LANE_SET):
        for lb in LANE_SET[ia:]:
            for i, ta in enumerate(teams[la]):
                for j, tb in enumerate(teams[lb]):
                    if la == lb and j <= i:
                        continue
                    seed += 1
                    jobs.append((la, i, lb, j, games, seed))
    with mp.get_context("fork").Pool(mp.cpu_count()) as pool:
        results = [g for chunk in pool.map(play, jobs, chunksize=8) for g in chunk]

    matrix = defaultdict(lambda: [0.0, 0])  # (lane, opp) -> wins, games
    lane_rows = defaultdict(list)
    card_drawn, card_played, card_win = Counter(), Counter(), defaultdict(lambda: [0.0, 0])
    home_drawn, home_played = Counter(), Counter()  # only in decks of the card's own lane
    reb_decides = [0, 0]
    for a, b in results:
        for me, opp in ((a, b), (b, a)):
            win = 1.0 if me["score"] > opp["score"] else 0.5 if me["score"] == opp["score"] else 0.0
            if me["lane"] != opp["lane"]:
                matrix[(me["lane"], opp["lane"])][0] += win
                matrix[(me["lane"], opp["lane"])][1] += 1
            lane_rows[me["lane"]].append((win, me))
            d = Counter(me["drawn"])
            p = Counter(me["played"])
            for name, n in d.items():
                card_drawn[name] += n
                card_played[name] += min(n, p[name])
                if CARD[name].lane in (me["lane"], "N"):
                    home_drawn[name] += n
                    home_played[name] += min(n, p[name])
                card_win[name][0] += win
                card_win[name][1] += 1
        ra, rb = a["stats"]["reb_pts"], b["stats"]["reb_pts"]
        if ra != rb and a["score"] != b["score"]:
            reb_decides[0] += (ra > rb) == (a["score"] > b["score"])
            reb_decides[1] += 1

    lines = [f"Lane gauntlet: {per_lane} teams per lane, {games} games per pair of teams, "
             f"{len(results)} games total. Rules: rebound track 8 spaces (1 pt/space), no assist cap.", ""]
    lines.append("== Lane win% (vs other lanes) and game flow (per team per game)")
    lines.append(f"{'lane':22} {'win%':>5} {'score':>6} {'reb':>5} {'ast+':>5} {'ast-':>5} {'maxA':>5} "
                 f"{'off%':>5} {'def%':>5} {'empty':>6} {'hot':>4} {'unplay':>6}")
    for l in LANE_SET:
        rows = lane_rows[l]
        w = sum(matrix[(l, o)][0] for o in LANE_SET if o != l)
        n = sum(matrix[(l, o)][1] for o in LANE_SET if o != l)
        st = lambda k: np.mean([r["stats"][k] for _, r in rows])
        off = np.mean([r["stats"]["off_cards"] / max(1, r["stats"]["off_turns"]) for _, r in rows])
        de = np.mean([r["stats"]["def_cards"] / max(1, r["stats"]["def_turns"]) for _, r in rows])
        empty = np.mean([(r["stats"]["empty_off"] + r["stats"]["empty_def"]) /
                         max(1, r["stats"]["off_turns"] + r["stats"]["def_turns"]) for _, r in rows])
        unplay = np.mean([len(r["drawn"]) - len(r["played"]) for _, r in rows])
        lines.append(f"{NAMES[l]:22} {100 * w / max(1, n):5.1f} {np.mean([r['score'] for _, r in rows]):6.1f} "
                     f"{st('reb_pts'):5.1f} {st('assists_earned'):5.1f} {st('assists_spent'):5.1f} "
                     f"{st('max_assists'):5.1f} {100 * off:5.1f} {100 * de:5.1f} {100 * empty:6.1f} "
                     f"{st('hot'):4.1f} {unplay:6.1f}")
    lines.append("  reb = rebound points; ast+/ast- = assists earned/spent; maxA = highest assist track;")
    lines.append("  off%/def% = turns a card was played; empty = turns with an empty hand; unplay = cards drawn, never played")
    lines.append(f"  team with more rebound points won {100 * reb_decides[0] / max(1, reb_decides[1]):.1f}% of games "
                 f"where rebound points differed")
    lines.append("")
    lines.append("== Matrix: row lane's win% vs column lane")
    lines.append(" " * 6 + "".join(f"{o:>7}" for o in LANE_SET))
    for l in LANE_SET:
        cells = []
        for o in LANE_SET:
            w, n = matrix[(l, o)]
            cells.append(f"{100 * w / n:7.1f}" if n else f"{'-':>7}")
        lines.append(f"{l:6}" + "".join(cells))
    lines.append("")
    lines.append("== Card play rate (share of drawn copies that got played) and win% of games where drawn")
    lines.append("  in-lane = only in decks of the card's own lane (all decks for Neutral); flag uses in-lane")
    lines.append(f"{'card':32} {'lane':4} {'rar':3} {'drawn':>6} {'play%':>6} {'in-lane':>7} {'win%':>6} flag")
    rate_in = lambda c: home_played[c.name] / max(1, home_drawn[c.name])
    for c in sorted(NEW_CARDS, key=rate_in):
        d = card_drawn[c.name]
        if not d:
            continue
        rate = card_played[c.name] / d
        w, n = card_win[c.name]
        flag = "DEAD" if rate_in(c) < 0.5 else "clunky" if rate_in(c) < 0.7 else ""
        lines.append(f"{c.name[:32]:32} {c.lane:4} {c.rarity:3} {d:6} {100 * rate:6.1f} {100 * rate_in(c):7.1f} "
                     f"{100 * w / n:6.1f} {flag}")
    out = "\n".join(lines) + "\n"
    name = f"sim_lanes{'_' + tag if tag else ''}.txt"
    (ROOT / "analysis/output" / name).write_text(out)
    print(out)


if __name__ == "__main__":
    main()
