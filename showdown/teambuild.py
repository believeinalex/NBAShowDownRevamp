"""Random legal roster construction under the Showdown cap rules."""
from __future__ import annotations

import random
from typing import Callable, Optional, Sequence

from .cards import POSITIONS, PlayerCard

CAP = 5000
TOP5_CAP = 4000


def is_legal(roster: Sequence[PlayerCard], cap: int = CAP, top5_cap: int = TOP5_CAP, max_size: int = 12) -> bool:
    if len(roster) > max_size or len({c.name for c in roster}) != len(roster):
        return False
    if sum(c.points for c in roster) > cap:
        return False
    if sum(sorted((c.points for c in roster), reverse=True)[:5]) > top5_cap:
        return False
    return can_field_lineup(roster)


def can_field_lineup(roster: Sequence[PlayerCard]) -> bool:
    """Is there an assignment of 5 distinct players to PG..C?"""
    def assign(i, used):
        if i == len(POSITIONS):
            return True
        for j, c in enumerate(roster):
            if j not in used and c.can_play(POSITIONS[i]) and assign(i + 1, used | {j}):
                return True
        return False
    return assign(0, frozenset())


def random_roster(pool: Sequence[PlayerCard], rng: random.Random, size: int = 8,
                  weight: Optional[Callable[[PlayerCard], float]] = None,
                  must: Sequence[PlayerCard] = (), cap: int = CAP, top5_cap: int = TOP5_CAP,
                  tries: int = 200) -> list[PlayerCard]:
    """Weighted random legal roster of `size` players (best effort)."""
    weight = weight or (lambda c: 1.0)
    for _ in range(tries):
        roster = list(must)
        candidates = [c for c in pool if c not in roster]
        rng.shuffle(candidates)
        candidates.sort(key=lambda c: -weight(c) * rng.random())
        for c in candidates:
            if len(roster) >= size:
                break
            trial = roster + [c]
            spent = sum(x.points for x in trial)
            slots_left = size - len(trial)
            if spent + 10 * slots_left > cap:
                continue
            if sum(sorted((x.points for x in trial), reverse=True)[:5]) > top5_cap:
                continue
            roster = trial
        if len(roster) == size and is_legal(roster, cap, top5_cap):
            return roster
    raise ValueError("could not build a legal roster")
