"""Roster-aware strategy deck building.

Idea: a card in hand is held until a good moment, so its worth is roughly the
best gain it would have offered over the opportunities it waits through. We
play practice games with the roster (any deck), and at every scoring roll ask
the bot what each pool card would gain right now. Then we greedily fill the
deck, valuing copy j of a card as the expected max gain over a shorter
window (extra copies compete for the same good moments).
"""
from __future__ import annotations

import random
from typing import Callable, Optional, Sequence

from .bots import HeuristicBot
from .cards import PlayerCard
from .effects import Card
from .game import Game, Team
from .rules import Rules

HOLD_WINDOW = 8  # card opportunities a held card typically waits through


def sample_gains(roster: Sequence[PlayerCard], pool: Sequence[Card],
                 opponent: Callable[[random.Random], Team], rng: random.Random,
                 games: int = 10, practice_deck: Optional[Sequence[Card]] = None,
                 rules: Rules = Rules(), bot: Optional[HeuristicBot] = None) -> dict[str, list[float]]:
    bot = bot or HeuristicBot()
    unique = list({c.name: c for c in pool}.values())
    gains: dict[str, list[float]] = {c.name: [] for c in unique}
    offense_cards = [c for c in unique if c.kind == "offense"]
    defense_cards = [c for c in unique if c.kind == "defense"]
    deck = list(practice_deck) if practice_deck is not None else [rng.choice(unique) for _ in range(40)]

    for _ in range(games):
        me = Team("me", list(roster), deck)
        g = Game(me, HeuristicBot(), opponent(rng), HeuristicBot(), rules=rules, rng=random.Random(rng.random()))
        mine = g.sides[0]

        def observe(game, ctx, mine=mine):
            if ctx.offense is mine:
                cards, offense = offense_cards, True
            else:
                cards, offense = defense_cards, False
            for card in cards:
                v = bot.card_gain(ctx, card, offense)
                gains[card.name].append(max(0.0, v) if v is not None else 0.0)

        g.observer = observe
        g.play()
    return gains


def expected_max(values: Sequence[float], window: int, rng: random.Random, samples: int = 200) -> float:
    if not values:
        return 0.0
    window = max(1, window)
    total = 0.0
    for _ in range(samples):
        total += max(rng.choice(values) for _ in range(window))
    return total / samples


def build_deck(gains: dict[str, list[float]], pool: Sequence[Card], size: int,
               rng: random.Random, max_copies: int = 4,
               available: Optional[dict[str, int]] = None) -> list[Card]:
    """Greedy deck from sampled gains. `available` caps copies (e.g. what was drafted)."""
    by_name = {c.name: c for c in pool}
    limit = {n: min(max_copies, (available or {}).get(n, max_copies)) for n in by_name}
    cache: dict[tuple[str, int], float] = {}

    def copy_value(name: str, j: int) -> float:
        key = (name, j)
        if key not in cache:
            cache[key] = expected_max(gains[name], round(HOLD_WINDOW / j), rng)
        return cache[key]

    counts = {n: 0 for n in by_name}
    deck: list[Card] = []
    while len(deck) < size:
        best, best_v = None, -1.0
        for n in by_name:
            if counts[n] < limit[n]:
                v = copy_value(n, counts[n] + 1)
                if v > best_v:
                    best, best_v = n, v
        if best is None:
            break  # pool exhausted
        counts[best] += 1
        deck.append(by_name[best])
    return deck


def card_report(gains: dict[str, list[float]], rng: random.Random) -> list[tuple[str, float, float]]:
    """(name, mean gain per opportunity, expected best-of-window) sorted by the latter."""
    rows = []
    for name, vals in gains.items():
        mean = sum(vals) / len(vals) if vals else 0.0
        rows.append((name, mean, expected_max(vals, HOLD_WINDOW, rng)))
    return sorted(rows, key=lambda r: -r[2])
