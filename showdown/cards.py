"""Player card model and CSV loading."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

POSITIONS = ("PG", "SG", "SF", "PF", "C")
# Playmat adjacency for double-teams: PG-SG-SF-PF-C
ADJACENT = {
    "PG": ("SG",),
    "SG": ("PG", "SF"),
    "SF": ("SG", "PF"),
    "PF": ("SF", "C"),
    "C": ("PF",),
}


@dataclass(frozen=True)
class Row:
    lo: int
    hi: int  # inclusive; 999 for open-ended "N+"
    pts: int
    ast: int
    reb: int


@dataclass(frozen=True)
class PlayerCard:
    num: int
    name: str
    team: str
    positions: tuple[str, ...]
    points: int  # team-building cost
    speed: int
    power: int
    three_pt: int
    rows: tuple[Row, ...]
    shot_line: int  # shot check succeeds on total >= shot_line
    keywords: tuple[str, ...] = ()  # e.g. ("Sniper",): archetype tags strategy cards can reference
    sim_value: float = field(default=0.0, compare=False)  # simulated margin value (pricing), for draft bots

    def result(self, total: int) -> Row:
        total = max(1, total)
        for row in self.rows:
            if row.lo <= total <= row.hi:
                return row
        raise ValueError(f"{self.name}: no chart row for {total}")

    def can_play(self, pos: str) -> bool:
        return pos in self.positions

    def __str__(self) -> str:
        return f"{self.name} ({'/'.join(self.positions)}, {self.points})"


def parse_chart(text: str) -> tuple[Row, ...]:
    rows = []
    for part in text.split("|"):
        rng, vals = part.split(":")
        pts, ast, reb = (int(x) for x in vals.split("/"))
        if rng.endswith("+"):
            lo, hi = int(rng[:-1]), 999
        else:
            lo, hi = (int(x) for x in rng.split("-"))
        rows.append(Row(lo, hi, pts, ast, reb))
    rows.sort(key=lambda r: r.lo)
    # validate contiguous coverage from 1 upward
    expect = 1
    for r in rows:
        if r.lo != expect:
            raise ValueError(f"chart gap/overlap at {expect}: {text}")
        expect = r.hi + 1
    if rows[-1].hi != 999:
        raise ValueError(f"chart has no open-ended top row: {text}")
    return tuple(rows)


def default_shot_line(rows: tuple[Row, ...]) -> int:
    """Shot Line is printed on cards but missing from our data.

    Rulebook example (McGrady): line between the 10-15 and 16-20 rows of a
    5-row star chart -> needs 16+, i.e. the second-highest row's lower bound.
    We use that convention until real Shot Lines are known.
    """
    return rows[-2].lo if len(rows) >= 2 else rows[-1].lo


def load_cards(path: str | Path) -> list[PlayerCard]:
    cards = []
    with open(path, newline="") as f:
        for rec in csv.DictReader(f):
            rows = parse_chart(rec["chart"])
            shot = rec.get("shot_line") or ""
            cards.append(
                PlayerCard(
                    num=int(rec["num"]),
                    name=rec["name"],
                    team=rec["team"],
                    positions=tuple(rec["positions"].split("/")),
                    points=int(rec["points"] or 0),
                    speed=int(rec["speed"]),
                    power=int(rec["power"]),
                    three_pt=int(rec["three_pt"] or 0),
                    rows=rows,
                    shot_line=int(shot) if shot else default_shot_line(rows),
                    keywords=tuple(k for k in (rec.get("keywords") or "").split("/") if k),
                    sim_value=float(rec.get("sim_value") or 0.0),
                )
            )
    return cards
