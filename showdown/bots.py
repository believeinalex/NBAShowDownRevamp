"""Heuristic bots. They value choices by exact expectation over the d20 and
over strategy-card die-roll branches."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from .cards import ADJACENT, POSITIONS, PlayerCard
from .effects import Card, View
from .game import Game, PlayerState, RollContext, Side


def p_at_least(target: int, modifier: int) -> float:
    """P(d20 + modifier >= target), with totals floored at 1."""
    return sum(1 for n in range(1, 21) if max(1, n + modifier) >= target) / 20


@lru_cache(maxsize=None)
def _standalone(card: PlayerCard, shift: int, w_ast: float, w_reb: float) -> float:
    total = 0.0
    for n in range(1, 21):
        r = card.result(n + shift)
        total += r.pts + w_ast * r.ast + w_reb * r.reb
    return total / 20


@dataclass
class HeuristicBot:
    w_ast: float = 0.6  # value of an assist from a chart result, in points
    w_reb: float = 0.8  # value of a rebound, in points
    assist_bank_value: float = 0.6  # value of keeping 1 banked assist
    card_value: float = 1.0  # value of a strategy card held in hand
    filter_value: float = 0.3  # value per card of drawing-then-discarding
    extra_card_value: float = 0.8
    stat_point_value: float = 0.3  # value of +1 Speed/Power for one roll
    card_threshold: float = 1.5  # min gain to play a card when cards are scarce
    use_cards: bool = True
    use_double_teams: bool = True

    # -- valuation -------------------------------------------------------
    def row_value(self, pts: int, ast: int, reb: int) -> float:
        return pts + self.w_ast * ast + self.w_reb * reb

    def expected_roll_value(self, ctx: RollContext) -> float:
        """Expected chart value of the scoring roll (offense's perspective)."""
        mod = ctx.roll_modifier()
        card = ctx.offense_player.card
        return sum(self.row_value(*ctx.adjust(card.result(n + mod))) for n in range(1, 21)) / 20

    def standalone_value(self, card: PlayerCard, markers: int = 0, game: Optional[Game] = None) -> float:
        shift = (game.rules.marker_value * markers) if (game and game.rules.hot_cold_markers) else 0
        return _standalone(card, shift, self.w_ast, self.w_reb)

    def shot_probability(self, game: Game, ps: PlayerState, bonus: int, three: bool) -> float:
        mod = bonus + (ps.card.three_pt if three else 0)
        if game.rules.hot_cold_markers and game.rules.markers_on_shot_checks:
            mod += game.rules.marker_value * ps.markers
        return p_at_least(ps.card.shot_line, mod)

    def marker_value(self, game: Game, side: Side, ps: PlayerState, hot: bool) -> float:
        """Value (to `side`) of `ps` receiving one hot (or cold) marker."""
        if not game.rules.hot_cold_markers or ps not in side.lineup.values():
            return 0.0
        rolls_left = (0 if ps.used else 1) + max(0, game.rules.quarters - game.quarter)
        if not hot and rolls_left > 1:
            rolls_left = 1 + (rolls_left - 1) * 0.5  # cold players often get benched
        delta = self.standalone_value(ps.card, ps.markers + (1 if hot else -1), game) - \
            self.standalone_value(ps.card, ps.markers, game)
        return delta * rolls_left

    def trade_reb_value(self, view: View) -> float:
        return 0.7 * max(0.0, 2 * self.assist_bank_value - self.w_reb)

    def card_gain(self, ctx: RollContext, card: Card, offense: bool) -> Optional[float]:
        """Expected gain (owner's perspective) of playing `card` now, or None if unplayable."""
        view = View(ctx, offense)
        if not card.can_play(view):
            return None
        sign = 1 if offense else -1
        saved = ctx.mods
        base = self.expected_roll_value(ctx)
        ctx.pending_discard_cost = card.discard_cost
        total = 0.0
        try:
            for p, effects in card.bundles():
                trial = saved.copy()
                for e in effects:
                    e.modify(trial)
                ctx.mods = trial
                roll = self.expected_roll_value(ctx)
                actions = sum(e.value(self, view) for e in effects)
                total += p * (sign * (roll - base) + actions)
        finally:
            ctx.mods = saved
            ctx.pending_discard_cost = 0
        return total - card.discard_cost * self.card_value

    def static_card_value(self, game: Game, side: Side, card: Card) -> float:
        """Average gain of `card` across current matchups (used to pick discards)."""
        opp = game.other(side)
        if not side.lineup or not opp.lineup:
            return self.card_value
        gains = []
        for pos in POSITIONS:
            if card.kind == "offense":
                ctx = RollContext(game, side, opp, pos, self._best_stat(game, side, opp, pos))
            else:
                ctx = RollContext(game, opp, side, pos, self._best_stat(game, opp, side, pos))
            g = self.card_gain(ctx, card, card.kind == "offense")
            gains.append(max(0.0, g) if g is not None else 0.0)
        return sum(gains) / len(gains)

    # -- lineup ----------------------------------------------------------
    def choose_lineup(self, game: Game, side: Side, quarter: int) -> dict[str, PlayerCard]:
        players = side.all_players()
        ranked = sorted(players, key=lambda ps: -self.standalone_value(ps.card, ps.markers, game))
        best, best_val = None, -1e9
        for pool in (ranked[:8], players):
            for combo in itertools.permutations(pool, 5):
                if all(ps.card.can_play(pos) for ps, pos in zip(combo, POSITIONS)):
                    val = sum(self.standalone_value(ps.card, ps.markers, game) for ps in combo)
                    if val > best_val:
                        best, best_val = combo, val
            if best is not None:
                break
        if best is None:
            raise ValueError(f"{side.team.name}: no legal lineup")
        return {pos: ps.card for pos, ps in zip(POSITIONS, best)}

    # -- double team -----------------------------------------------------
    def _opp_ev(self, game: Game, side: Side, pos: str) -> float:
        opp = game.other(side)
        return max(self.expected_roll_value(RollContext(game, opp, side, pos, s)) for s in ("speed", "power"))

    def choose_double_team(self, game: Game, side: Side) -> Optional[tuple[str, str]]:
        if not self.use_double_teams:
            return None
        side.double_team = None
        base = {pos: self._opp_ev(game, side, pos) for pos in POSITIONS}
        best, best_gain = None, 0.25
        for helped in POSITIONS:
            for helper in ADJACENT[helped]:
                side.double_team = (helped, helper)
                gain = (base[helped] - self._opp_ev(game, side, helped)) - \
                       (self._opp_ev(game, side, helper) - base[helper])
                if gain > best_gain:
                    best, best_gain = (helped, helper), gain
        side.double_team = None
        return best

    # -- turn decisions --------------------------------------------------
    def choose_scorer(self, game: Game, side: Side) -> str:
        unused = [pos for pos, ps in side.lineup.items() if not ps.used]

        def key(pos):
            card = side.lineup[pos].card
            exp_ast = sum(card.result(n).ast for n in range(1, 21)) / 20
            return exp_ast, -self.standalone_value(card)

        return max(unused, key=key)  # assist producers first, stars last

    def _best_stat(self, game: Game, side: Side, opp: Side, pos: str) -> str:
        return max(("speed", "power"),
                   key=lambda s: self.expected_roll_value(RollContext(game, side, opp, pos, s)))

    def choose_stat(self, game: Game, side: Side, pos: str) -> str:
        return self._best_stat(game, side, game.other(side), pos)

    def _remaining_rolls(self, game: Game, side: Side) -> int:
        this_q = sum(1 for ps in side.lineup.values() if not ps.used)
        return this_q + 5 * max(0, game.rules.quarters - game.quarter)

    def _budget(self, game: Game, side: Side) -> float:
        """Cards available per remaining card opportunity (offense + defense)."""
        future = game.rules.draw_per_quarter * max(0, game.rules.quarters - game.quarter)
        cards = len(side.hand) + min(future, len(side.library))
        return cards / max(1, 2 * self._remaining_rolls(game, side))

    def choose_card(self, game: Game, ctx: RollContext, offense: bool) -> Optional[Card]:
        side = ctx.offense if offense else ctx.defense
        if not self.use_cards or not side.hand:
            return None
        kind = "offense" if offense else "defense"
        best, best_gain = None, 0.0
        seen = set()
        for card in side.hand:
            if card.kind != kind or card.name in seen:
                continue
            seen.add(card.name)
            gain = self.card_gain(ctx, card, offense)
            if gain is not None and gain > best_gain:
                best, best_gain = card, gain
        if best is None:
            return None
        tau = max(0.0, 1.0 - self._budget(game, side)) * self.card_threshold
        return best if best_gain >= tau else None

    def choose_assists(self, game: Game, ctx: RollContext, natural: int) -> int:
        side = ctx.offense
        bank = 0.0 if self._remaining_rolls(game, side) <= 1 else self.assist_bank_value
        total = natural + ctx.roll_modifier()
        card = ctx.offense_player.card
        best_k, best_val = 0, -1e9
        for k in range(side.assists + 1):
            val = self.row_value(*ctx.adjust(card.result(total + k))) - bank * k
            if val > best_val + 1e-9:
                best_k, best_val = k, val
        return best_k

    def choose_discards(self, game: Game, side: Side, n: int, exclude: Optional[Card]) -> list[Card]:
        candidates = [c for c in side.hand if c is not exclude]
        candidates.sort(key=lambda c: self.static_card_value(game, side, c))
        return candidates[:n]

    def choose_brute_force(self, game: Game, side: Side, max_discard: int, per_card: int) -> int:
        return min(max_discard, len(side.hand)) if per_card > self.card_value else 0

    def choose_foul_shooter(self, game: Game, side: Side) -> PlayerState:
        return max(side.lineup.values(), key=lambda ps: self.shot_probability(game, ps, 10, False))

    def choose_trade(self, game: Game, ctx: RollContext, pts: int, ast: int, reb: int) -> bool:
        return 2 * self.assist_bank_value > self.w_reb
