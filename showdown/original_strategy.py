"""The 50 original 2002 NBA Showdown strategy cards (S01-S50).

Raw text lives in data/original_2002_strategy.csv; this module encodes each
card in the effects language. Conditional text ("If this player has ...") is
treated as a play requirement: the card could legally be played without it,
but it would do nothing, so bots never do.
"""
from __future__ import annotations

from .effects import (Adjust, Branch, BruteForce, Card, DoubleTeamRelief, DrawDiscard, ExtraCard, FoulShots,
                      GiveMarker, LoseAssists, OpponentFoulShot, QuarterBuff, Rebound, RollBonus, Score, ShotCheck,
                      StatMod, TeamHotMarkers, TradeRebForAst, View, ZeroPoints)


def more(stat: str, by: int = 1):
    return lambda v: v.my_stat(stat) >= v.opp_stat(stat) + by


def less(stat: str):
    return lambda v: v.my_stat(stat) < v.opp_stat(stat)


def at_least(stat: str, n: int):
    return lambda v: v.my_stat(stat) >= n


def all_of(*conds):
    return lambda v: all(c(v) for c in conds)


def any_of(*conds):
    return lambda v: any(c(v) for c in conds)


def is_hot(v: View) -> bool:
    return v.me.markers > 0


def opp_is_cold(v: View) -> bool:
    return v.opp.markers < 0


def opp_double_teaming_elsewhere(v: View) -> bool:
    dt = v.opponent.double_team
    return bool(dt) and dt[1] == v.ctx.pos


def i_am_double_teaming(v: View) -> bool:
    dt = v.owner.double_team
    return bool(dt) and dt[1] == v.ctx.pos


def benched_last_quarter(v: View) -> bool:
    return v.me.benched_last_quarter


def build() -> list[Card]:
    O, D = "offense", "defense"
    return [
        # ------------------------------------------------------------- offense
        Card("S01", "3 Pointer", O, [ShotCheck("this", 2, 3, three=True)], keyword="3 Point"),
        Card("S02", "Aggressive Play", O, [Branch([(1, 4, [FoulShots("opposing", 2)]), (5, 20, [RollBonus(3)])])]),
        Card("S03", "Alley-Oop", O, [Score("this", 2), Adjust(ast=1)], keyword="Dunk", discard_cost=1,
             requires=any_of(at_least("speed", 15), at_least("power", 15))),
        Card("S04", "And One!", O, [Score("this", 1)]),
        Card("S05", "Blink and You'll Miss Him", O, [StatMod("off", speed=2)]),
        Card("S06", "Brute Force", O, [BruteForce(3, 2)], keyword="Dunk", requires=at_least("power", 15)),
        Card("S07", "Clean the Glass", O, [Adjust(reb=1)]),
        Card("S08", "Clutch Shot", O, [ShotCheck("this", 4, 2, cold_naturals=(1, 2), hot_naturals=(19, 20))]),
        Card("S09", "Double-Foul", O, [OpponentFoulShot()], keyword="Foul Shot"),
        Card("S10", "Drive the Lane", O,
             [FoulShots("this", 2), Branch([(1, 16, []), (17, 20, [GiveMarker("opposing", hot=False)])])],
             keyword="Foul Shot", requires=more("speed")),
        Card("S11", "Find the Open Man", O, [RollBonus(4)], requires=opp_double_teaming_elsewhere),
        Card("S12", "From Way Downtown!", O,
             [ShotCheck("this", 1, 3, three=True, cold_naturals=(1, 2, 3), hot_naturals=(18, 19, 20))],
             keyword="3 Point"),
        Card("S13", "Half-Court Set", O, [Adjust(ast=1)]),
        Card("S14", "He's Heating Up!", O, [Branch([(1, 15, []), (16, 20, [GiveMarker("this", hot=True)])])]),
        Card("S15", "Hot Hand", O, [FoulShots("this", 3)], keyword="Foul Shot", requires=is_hot),
        Card("S16", "It's My Job-It's What I Do", O, [ZeroPoints(), QuarterBuff("others", off=1)]),
        Card("S17", "Jumper", O, [ShotCheck("this", 5, 2)]),
        Card("S18", "Killer Crossover", O,
             [Branch([(1, 18, []), (19, 20, [GiveMarker("this", True), GiveMarker("opposing", False)])])]),
        Card("S19", "Layup", O, [Score("this", 2)], requires=all_of(more("speed", 2), more("power", 2))),
        Card("S20", "Outside Pick", O, [ShotCheck("this", 7, 3, three=True)], keyword="3 Point", discard_cost=1),
        Card("S21", "Power Move", O, [StatMod("off", power=2)]),
        Card("S22", "Rimshaker", O, [Score("this", 2), GiveMarker("this", True)],
             requires=all_of(at_least("power", 15), is_hot)),
        Card("S23", "Run 'N Gun", O, [Score("this", 2), LoseAssists("yours", 1)]),
        Card("S24", "Scrapping in the Paint", O, [Branch([(1, 10, [Adjust(reb=-1)]), (11, 20, [Adjust(reb=2)])])]),
        Card("S25", "Slam Dunk", O, [Score("this", 2)], keyword="Dunk", requires=more("power", 4),
             note="Source text truncated after 'he scores'; 2 points assumed."),
        Card("S26", "Starting the Fast Break", O, [TradeRebForAst()]),
        Card("S27", "Take Two", O, [FoulShots("this", 2)], keyword="Foul Shot"),
        Card("S28", "Time-Out", O, [StatMod("off", speed=1, power=1)]),
        Card("S29", "Tomahawk Dunk", O, [Score("this", 2), Branch([(1, 19, []), (20, 20, [TeamHotMarkers()])])],
             keyword="Dunk", discard_cost=1),
        Card("S30", "Wham Bam Slam!", O,
             [Score("this", 2), Branch([(1, 18, []), (19, 20, [GiveMarker("this", True)])])],
             requires=all_of(at_least("power", 16), more("speed"))),
        # ------------------------------------------------------------- defense
        Card("S31", "All Over the Place", D, [DoubleTeamRelief(1)],
             requires=all_of(i_am_double_teaming, more("speed"))),
        Card("S32", "Anticipate the Pass", D, [LoseAssists("opposing", 2, min_have=6)],
             requires=lambda v: v.opponent.assists >= 6),
        Card("S33", "Boxing Out", D, [Rebound(1)]),
        Card("S34", "Change in Strategy", D, [DrawDiscard(2, 2), ExtraCard()]),
        Card("S35", "De-fense! De-fense!", D, [QuarterBuff("all", off=-2, deff=2)]),
        Card("S36", "Defensive Stopper", D, [StatMod("def", 5, 5)], requires=benched_last_quarter),
        Card("S37", "Get the Crowd Into It!", D,
             [Branch([(1, 6, []), (7, 18, [StatMod("def", 2, 2)]),
                      (19, 20, [StatMod("def", 2, 2), GiveMarker("this", True)])])]),
        Card("S38", "Good D!", D, [StatMod("def", 2, 2)]),
        Card("S39", "Good Position", D, [StatMod("def", power=4)]),
        Card("S40", "Guard the Paint", D, [StatMod("def", 6, 6), FoulShots("opposing", 4)], keyword="Foul Shot"),
        Card("S41", "Pick His Pocket", D, [LoseAssists("opposing", 1)], requires=more("speed")),
        Card("S42", "Play 'Em Tight", D, [StatMod("def", 4, 4), FoulShots("opposing", 2)], keyword="Foul Shot"),
        Card("S43", "Quick Feet", D, [StatMod("def", speed=4)]),
        Card("S44", "Raising the Bar", D,
             [ShotCheck("opposing", 0, 2, on_miss=[ShotCheck("this", 5, 2, on_make=[Rebound(1)])])]),
        Card("S45", "Rejected!", D, [Adjust(pts=-2)], requires=at_least("power", 14)),
        Card("S46", "Switching Strategies", D, [DrawDiscard(3, 2)], requires=all_of(less("speed"), less("power"))),
        Card("S47", "Taking the Charge", D,
             [Branch([(1, 11, []), (12, 20, [Adjust(pts=-2), LoseAssists("opposing", 1)])])],
             requires=more("speed")),
        Card("S48", "This Is My House!", D, [ZeroPoints()], discard_cost=1,
             requires=all_of(more("speed"), more("power"))),
        Card("S49", "Tough Shot", D, [Adjust(pts=-3, reb=1)]),
        Card("S50", "Turnover", D, [DrawDiscard(2, 0)], requires=opp_is_cold),
    ]


ORIGINAL_CARDS = build()
BY_NAME = {c.name: c for c in ORIGINAL_CARDS}


def deck(names_counts: dict[str, int]) -> list[Card]:
    """Build a deck from {card name: copies} (max 4 each). Cards are stateless, so copies share objects."""
    out = []
    for name, n in names_counts.items():
        assert n <= 4, f"max 4 copies: {name}"
        out.extend([BY_NAME[name]] * n)
    return out


def random_deck(rng, size: int = 40, max_copies: int = 4) -> list[Card]:
    names = [c.name for c in ORIGINAL_CARDS]
    counts: dict[str, int] = {}
    while sum(counts.values()) < size:
        n = rng.choice(names)
        if counts.get(n, 0) < max_copies:
            counts[n] = counts.get(n, 0) + 1
    return deck(counts)
