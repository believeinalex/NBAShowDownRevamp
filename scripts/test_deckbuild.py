"""Does roster-aware deckbuilding beat random decks?  Mirror matches: same roster
on both sides, built deck vs random deck.

usage: python scripts/test_deckbuild.py [rosters] [games_per_roster]
"""
import multiprocessing as mp
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.calibrate import lineup  # noqa: E402
from showdown.bots import HeuristicBot  # noqa: E402
from showdown.deckbuild import build_deck, sample_gains  # noqa: E402
from showdown.game import Game, Team  # noqa: E402
from showdown.original_strategy import ORIGINAL_CARDS, random_deck  # noqa: E402


def opponent(rng):
    return Team("opp", lineup(rng, set()), random_deck(rng))


def run(args):
    seed, games = args
    rng = random.Random(seed)
    roster = lineup(rng, set())
    gains = sample_gains(roster, ORIGINAL_CARDS, opponent, rng, games=10)
    built = build_deck(gains, ORIGINAL_CARDS, 40, rng)
    margins = []
    for i in range(games):
        rand = random_deck(rng)
        r = Game(Team("built", roster, built), HeuristicBot(), Team("rand", roster, rand), HeuristicBot(),
                 rng=random.Random(seed * 100 + i)).play()
        margins.append(r.scores[0] - r.scores[1])
    return [c.name for c in roster], Counter(c.name for c in built), margins


if __name__ == "__main__":
    rosters = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    with mp.Pool(mp.cpu_count()) as pool:
        results = pool.map(run, [(s, games) for s in range(rosters)])
    allm = [m for _, _, ms in results for m in ms]
    wins = sum(m > 0 for m in allm) + 0.5 * sum(m == 0 for m in allm)
    print(f"built vs random: margin {statistics.mean(allm):+.2f} ± {statistics.stdev(allm)/len(allm)**.5:.2f}, "
          f"win rate {wins/len(allm):.1%}  ({len(allm)} games)")
    total = Counter()
    for _, deck, _ in results:
        total.update(deck)
    print("\nmost-used cards across built decks (copies per deck):")
    for name, n in total.most_common(20):
        print(f"  {n/len(results):4.1f}  {name}")
    print("\nnever chosen:", sorted(set(c.name for c in ORIGINAL_CARDS) - set(total)))
    print("\nexample:", results[0][0])
    for name, n in results[0][1].most_common():
        print(f"  {n} {name}")
