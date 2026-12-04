"""Cube draft simulation: packs, draft bots, post-draft team building.

A pick is either a PlayerCard or a strategy Card. Draft bots value:
  * players by how much they raise the best 5-man starting value (sum of sim_value)
    under the 4000 top-5 cap, plus a bonus when the player feeds a lane they're in;
  * strategy cards by measured power (analysis/output/card_power.txt), interpolated
    between off-lane and in-lane power by how well their picks so far fit that lane.
"""
from __future__ import annotations

import itertools
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Sequence, Union


from .cards import PlayerCard
from .deckbuild import HOLD_WINDOW, build_deck, expected_max, sample_gains
from .effects import Card
from .game import Team
from .teambuild import CAP, TOP5_CAP, can_field_lineup, is_legal

Pick = Union[PlayerCard, Card]
ROOT = Path(__file__).resolve().parents[1]
UNIT = 10  # costs are multiples of 10
REPLACEMENT = -14.0  # sim_value of a freely available scrub (cost ~10-30)
LANE_KEYWORD = {"P": "Sniper", "B": "Bruiser", "D": "Stopper", "M": "Microwave"}
STAR = 900


def load_power(path: Path = ROOT / "analysis/output/card_power.txt") -> dict[str, tuple[float, float]]:
    """card num -> (in-lane power, off-lane power)."""
    out = {}
    for line in path.read_text().splitlines():
        m = re.match(r"^([A-Z]\d\d) .*?\s([NPBHDME])\s+([CUR])\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            out[m.group(1)] = (float(m.group(4)), float(m.group(5)))
    return out


def is_player(x: Pick) -> bool:
    return isinstance(x, PlayerCard)


# ------------------------------------------------------------------ roster value
def best_five(players: Sequence[PlayerCard], cap: int = TOP5_CAP) -> float:
    """Max sum of sim_value over up to 5 players with total cost <= cap; empty slots
    are filled by replacement scrubs. Positions are ignored (checked at build time)."""
    import numpy as np  # lazy: the browser build plays games without numpy

    n = cap // UNIT
    neg = -1e9
    dp = np.full((6, n + 1), neg)
    dp[0, :] = 0.0
    for p in players:
        c = p.points // UNIT
        v = p.sim_value
        for k in range(5, 0, -1):
            if c <= n:
                cand = np.full(n + 1, neg)
                cand[c:] = dp[k - 1, : n + 1 - c] + v
                np.maximum(dp[k], cand, out=dp[k])
    best = max(dp[k].max() + (5 - k) * REPLACEMENT for k in range(6) if dp[k].max() > neg / 2)
    return float(best)


# ------------------------------------------------------------------ bot
@dataclass
class DraftBot:
    name: str
    power: dict[str, tuple[float, float]]
    rng: random.Random
    picks: list = field(default_factory=list)
    card_weight: float = 0.65  # a deck slot is drawn ~16/25 of games
    replacement_card: float = 1.0  # power of the cards still available late
    lane_bonus: float = 0.35  # value of a lane player per committed lane card (max 6 cards)
    noise: float = 0.4
    commit: float = 0.0  # after pick 8, value penalty for cards outside the bot's top 2 lanes

    def players(self) -> list[PlayerCard]:
        return [p for p in self.picks if is_player(p)]

    def cards(self) -> list[Card]:
        return [p for p in self.picks if not is_player(p)]

    def lane_cards(self, lane: str) -> int:
        return sum(1 for c in self.cards() if c.lane == lane)

    def lane_fit(self, lane: str) -> float:
        ps = self.players()
        if lane == "N":
            return 1.0
        if lane in LANE_KEYWORD:
            n = sum(LANE_KEYWORD[lane] in p.keywords for p in ps)
            fit = n / 3
        elif lane == "E":  # role players: at most half the cost of your top player
            top = max((p.points for p in ps), default=0)
            fit = sum(2 * p.points <= top for p in ps) / 6
        else:  # H: a star and room to pair him with cheap players
            top = max((p.points for p in ps), default=0)
            fit = 1.0 if top >= 1100 else 0.7 if top >= STAR else 0.0
        return min(1.0, fit + 0.08 * self.lane_cards(lane))

    def top_lanes(self, n: int = 2) -> list[str]:
        lanes = [lane for lane in "PBHDME"]
        return sorted(lanes, key=lambda l: -(self.lane_cards(l) + 3 * self.lane_fit(l)))[:n]

    def card_value(self, c: Card) -> float:
        pin, poff = self.power.get(c.num, (1.0, 1.0))
        p = poff + (pin - poff) * self.lane_fit(c.lane)
        v = self.card_weight * (p - self.replacement_card)
        if self.commit and c.lane != "N" and len(self.picks) >= 8 and c.lane not in self.top_lanes():
            v -= self.commit
        return v

    def player_lanes(self, p: PlayerCard) -> list[str]:
        lanes = [lane for lane, word in LANE_KEYWORD.items() if word in p.keywords]
        top = max((q.points for q in self.players()), default=0)
        if 2 * p.points <= top:
            lanes.append("E")
        if p.points >= STAR:
            lanes.append("H")
        return lanes

    def player_value(self, p: PlayerCard, base: float) -> float:
        gain = best_five(self.players() + [p]) - base
        synergy = sum(min(6, self.lane_cards(lane)) for lane in self.player_lanes(p)) * self.lane_bonus
        return gain + synergy

    def need(self, picks_left: int) -> tuple[float, float]:
        """Extra value when a pile is short with few picks left."""
        np_, nc = len(self.players()), len(self.cards())
        p_short = max(0, 10 - np_)
        c_short = max(0, 25 - nc)
        bp = 4.0 if p_short > 0 and picks_left <= p_short + c_short + 6 else 0.0
        bc = 3.0 if c_short > 0 and picks_left <= p_short + c_short + 6 else 0.0
        return bp, bc

    def choose(self, pack: list[Pick], picks_left: int) -> Pick:
        base = best_five(self.players())
        bp, bc = self.need(picks_left)
        best, best_v = None, -1e9
        for x in pack:
            if is_player(x):
                v = self.player_value(x, base) + bp
                for pos in ("PG", "C"):
                    if x.can_play(pos) and sum(p.can_play(pos) for p in self.players()) < 2 and picks_left < 25:
                        v += 2.0
            else:
                v = self.card_value(x) + bc
            v += self.rng.gauss(0, self.noise)
            if v > best_v:
                best, best_v = x, v
        return best

    def primary_lane(self, deck: Sequence[Card]) -> str:
        counts = Counter(c.lane for c in deck if c.lane != "N")
        return counts.most_common(1)[0][0] if counts else "N"


# ------------------------------------------------------------------ draft
def make_packs(players: Sequence[PlayerCard], strategy: Sequence[Card], drafters: int, rng: random.Random,
               packs_each: int = 3, pack_size: int = 15) -> list[list[list[Pick]]]:
    """packs[round][seat]. Uses a random subset of the cube when fewer than 8 drafters."""
    need = drafters * packs_each * pack_size
    cube: list[Pick] = list(players) + list(strategy)
    if need > len(cube):
        raise ValueError(f"cube has {len(cube)} cards, need {need}")
    # keep the player/strategy ratio of the full cube in the subset
    n_players = round(need * len(players) / len(cube))
    chosen = rng.sample(list(players), n_players) + rng.sample(list(strategy), need - n_players)
    rng.shuffle(chosen)
    it = iter(chosen)
    return [[[next(it) for _ in range(pack_size)] for _ in range(drafters)] for _ in range(packs_each)]


def run_draft(bots: list[DraftBot], packs: list[list[list[Pick]]]) -> list[list[tuple[int, Pick]]]:
    """Returns each seat's picks as (pick number, card)."""
    n = len(bots)
    log: list[list[tuple[int, Pick]]] = [[] for _ in range(n)]
    total = sum(len(packs[r][0]) for r in range(len(packs)))
    pick_no = 0
    for r, round_packs in enumerate(packs):
        packs_now = [list(p) for p in round_packs]
        direction = 1 if r % 2 == 0 else -1
        while any(packs_now):
            pick_no += 1
            for seat, bot in enumerate(bots):
                pack = packs_now[seat]
                if not pack:
                    continue
                choice = bot.choose(pack, total - pick_no + 1)
                pack.remove(choice)
                bot.picks.append(choice)
                log[seat].append((pick_no, choice))
            packs_now = [packs_now[(s - direction) % n] for s in range(n)]
    return log


# ------------------------------------------------------------------ post-draft build
def lane_fit_bonus(combo: Sequence[PlayerCard], lane: Optional[str]) -> float:
    """How well a starting five turns on `lane`'s cards (0..1)."""
    if lane is None or lane == "N":
        return 0.0
    if lane in LANE_KEYWORD:
        return min(1.0, sum(LANE_KEYWORD[lane] in p.keywords for p in combo) / 3)
    if lane == "E":
        top = max(p.points for p in combo)
        return min(1.0, sum(2 * p.points <= top for p in combo) / 3)
    costs = sorted((p.points for p in combo), reverse=True)  # H: a superstar
    return 1.0 if costs[0] >= 2 * costs[1] else 0.0


def build_roster(players: Sequence[PlayerCard], size: int = 8, lane: Optional[str] = None,
                 weight: float = 0.0) -> list[PlayerCard]:
    """Best legal starting five by sim_value (+ weight x lane fit), then the best bench that fits."""
    pool = sorted(players, key=lambda p: -p.sim_value)[:18]
    best, best_v = None, -1e9
    for combo in itertools.combinations(pool, 5):
        if sum(p.points for p in combo) > TOP5_CAP:
            continue
        v = sum(p.sim_value for p in combo) + weight * lane_fit_bonus(combo, lane)
        if v > best_v and can_field_lineup(combo):
            best, best_v = list(combo), v
    if best is None:
        raise ValueError("no legal starting five")
    roster = best
    for p in sorted(players, key=lambda p: -p.sim_value):
        if len(roster) >= size:
            break
        if p not in roster and is_legal(roster + [p], CAP, TOP5_CAP):
            roster.append(p)
    return roster


def deck_value(gains: dict[str, list[float]], deck: Sequence[Card], rng: random.Random) -> float:
    """Expected margin from the deck: each card's held-card power, times the chance it's drawn."""
    seen = Counter()
    total = 0.0
    for c in deck:
        seen[c.name] += 1
        total += expected_max(gains[c.name], round(HOLD_WINDOW / seen[c.name]), rng, samples=60)
    return total * min(1.0, 16 / max(1, len(deck)))


def build_team(name: str, picks: Sequence[Pick], opponent_fn, rng: random.Random,
               deck_size: int = 25, practice_games: int = 3) -> Team:
    """Try a plain roster and lane-leaning rosters for the two lanes most drafted; keep the
    roster+deck with the best estimated value."""
    players = [p for p in picks if is_player(p)]
    cards = [p for p in picks if not is_player(p)]
    counts = Counter(c.name for c in cards)
    unique = list({c.name: c for c in cards}.values())
    lanes = [l for l, _ in Counter(c.lane for c in cards if c.lane != "N").most_common(2)]
    options = [(None, 0.0)] + [(l, w) for l in lanes for w in (8.0, 20.0)]
    best, best_v, tried = None, -1e9, set()
    for lane, w in options:
        try:
            roster = build_roster(players, lane=lane, weight=w)
        except ValueError:
            continue
        key = tuple(sorted(p.name for p in roster))
        if key in tried:
            continue
        tried.add(key)
        gains = sample_gains(roster, unique, opponent_fn, rng, games=practice_games, practice_deck=cards)
        deck = build_deck(gains, unique, min(deck_size, len(cards)), rng, available=counts)
        starters = sorted(roster, key=lambda p: -p.sim_value)[:5]
        v = sum(p.sim_value for p in starters) + deck_value(gains, deck, rng)
        if v > best_v:
            best, best_v = Team(name, roster, deck), v
    if best is None:
        raise ValueError("no legal roster")
    return best
