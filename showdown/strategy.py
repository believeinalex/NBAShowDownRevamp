"""Data-driven strategy cards.

Most original-style effects reduce to a handful of modifiers, so a card is a
bundle of them. Offensive cards are played on the scoring player; defensive
cards on the defender, with their modifiers applying to the same scoring roll
(negative values hurt the offense).

Cards whose text doesn't fit can provide a `custom` hook later.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional


@dataclass(frozen=True)
class ShotCheck:
    bonus: int = 0
    points: int = 2
    uses_3pt: bool = False


@dataclass(frozen=True)
class StrategyCard:
    name: str
    kind: str  # "offense" | "defense"
    keyword: str = ""
    text: str = ""
    # stat modifiers for this roll only
    off_speed: int = 0
    off_power: int = 0
    def_speed: int = 0
    def_power: int = 0
    roll_bonus: int = 0  # added to (or, if negative, subtracted from) the scoring roll
    # adjustments applied after the chart lookup
    d_pts: int = 0
    d_ast: int = 0
    d_reb: int = 0
    shot_check: Optional[ShotCheck] = None  # extra shot check for the offense
    foul_shots: int = 0  # foul shots awarded to the offense
    # requirement: name of a predicate in REQUIREMENTS, e.g. "more_power"
    requires: str = ""
    placeholder: bool = False
    custom: Optional[Callable] = field(default=None, compare=False, hash=False)


def _more(stat):
    return lambda ctx: ctx.off_stat_base(stat) > ctx.def_stat_base(stat)


REQUIREMENTS: dict[str, Callable] = {
    "": lambda ctx: True,
    "more_speed": _more("speed"),
    "more_power": _more("power"),
    "chose_speed": lambda ctx: ctx.stat == "speed",
    "chose_power": lambda ctx: ctx.stat == "power",
    "has_3pt": lambda ctx: ctx.offense_player.card.three_pt > 0,
    "is_hot": lambda ctx: ctx.offense_player.markers > 0,
    "opp_is_hot": lambda ctx: ctx.offense_player.markers > 0,
}


def requirement_met(card: StrategyCard, ctx) -> bool:
    return REQUIREMENTS[card.requires](ctx)


# ---------------------------------------------------------------------------
# PLACEHOLDER cards: the original 50 cards' texts are not yet known. These are
# generic effects in the spirit of the original names, used only so the engine
# and bots have something to play while we gather/design real card text.
# ---------------------------------------------------------------------------
PLACEHOLDER_CARDS = [
    StrategyCard("Drive the Lane", "offense", text="+3 Speed on offense.", off_speed=3, placeholder=True),
    StrategyCard("Power Move", "offense", text="+3 Power on offense.", off_power=3, placeholder=True),
    StrategyCard("Half-Court Set", "offense", text="+2 to the scoring roll.", roll_bonus=2, placeholder=True),
    StrategyCard("Jumper", "offense", keyword="Jumper", text="Shot check: +2 PTS if made.",
                 shot_check=ShotCheck(0, 2), placeholder=True),
    StrategyCard("3 Pointer", "offense", keyword="3 Point", text="3-pt shot check: +3 PTS if made.",
                 shot_check=ShotCheck(0, 3, uses_3pt=True), placeholder=True),
    StrategyCard("Clean the Glass!", "offense", text="+2 REB on this roll.", d_reb=2, placeholder=True),
    StrategyCard("Find the Open Man", "offense", text="+2 AST on this roll.", d_ast=2, placeholder=True),
    StrategyCard("Brute Force", "offense", text="If more Power: +4 to the roll.", requires="more_power",
                 roll_bonus=4, placeholder=True),
    StrategyCard("Play 'Em Tight", "defense", text="Defender +3 Speed and +3 Power.", def_speed=3, def_power=3,
                 placeholder=True),
    StrategyCard("Tough Shot", "defense", text="-3 to the scoring roll.", roll_bonus=-3, placeholder=True),
    StrategyCard("Boxing Out", "defense", text="-2 REB on this roll.", d_reb=-2, placeholder=True),
    StrategyCard("Rejected!", "defense", text="-2 PTS on this roll.", d_pts=-2, placeholder=True),
]


def placeholder_deck(size: int) -> list[StrategyCard]:
    """A deck of `size` cards cycling through the placeholders (max 4 copies each)."""
    deck = []
    i = 0
    while len(deck) < size:
        card = PLACEHOLDER_CARDS[i % len(PLACEHOLDER_CARDS)]
        if sum(c.name == card.name for c in deck) < 4:
            deck.append(card)
        i += 1
        if i > size * 10:
            break
    return deck


_INT_FIELDS = ("off_speed", "off_power", "def_speed", "def_power", "roll_bonus", "d_pts", "d_ast", "d_reb",
               "foul_shots")


def load_strategy_cards(path: str | Path) -> list[StrategyCard]:
    """CSV columns: name,kind,keyword,text,<int fields>,shot_bonus,shot_points,shot_3pt,requires"""
    cards = []
    with open(path, newline="") as f:
        for rec in csv.DictReader(f):
            kw = {k: int(rec.get(k) or 0) for k in _INT_FIELDS}
            shot = None
            if rec.get("shot_points"):
                shot = ShotCheck(int(rec.get("shot_bonus") or 0), int(rec["shot_points"]),
                                 rec.get("shot_3pt", "").strip().lower() in ("1", "true", "yes"))
            cards.append(StrategyCard(name=rec["name"], kind=rec["kind"], keyword=rec.get("keyword", ""),
                                      text=rec.get("text", ""), shot_check=shot,
                                      requires=rec.get("requires", ""), **kw))
    return cards
