"""Heuristic bots. They evaluate choices by exact expectation over the d20."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Optional

from .cards import ADJACENT, POSITIONS, PlayerCard
from .game import Game, RollContext, Side
from .strategy import StrategyCard, requirement_met


def p_at_least(target: int, modifier: int) -> float:
    """P(d20 + modifier >= target), with totals floored at 1."""
    hits = sum(1 for n in range(1, 21) if max(1, n + modifier) >= target)
    return hits / 20


@dataclass
class HeuristicBot:
    w_ast: float = 0.6  # value of an assist (chart result) in points
    w_reb: float = 0.8  # value of a rebound in points
    assist_bank_value: float = 0.6  # value of keeping 1 banked assist
    card_threshold: float = 1.5  # min gain (pts) to play a card when cards are scarce
    use_cards: bool = True
    use_double_teams: bool = True

    # -- valuation -------------------------------------------------------
    def row_value(self, pts: int, ast: int, reb: int) -> float:
        return pts + self.w_ast * ast + self.w_reb * reb

    def expected_roll_value(self, ctx: RollContext) -> float:
        mod = ctx.roll_modifier()
        card = ctx.offense_player.card
        total = 0.0
        for n in range(1, 21):
            row = card.result(n + mod)
            total += self.row_value(*ctx.adjust(row))
        ev = total / 20
        for c in ctx.cards():
            if c.shot_check:
                sc = c.shot_check
                m = sc.bonus + (card.three_pt if sc.uses_3pt else 0)
                if ctx.game.rules.hot_cold_markers and ctx.game.rules.markers_on_shot_checks:
                    m += ctx.game.rules.marker_value * ctx.offense_player.markers
                ev += sc.points * p_at_least(card.shot_line, m)
            if c.foul_shots:
                ev += c.foul_shots * p_at_least(card.shot_line, 10)
        return ev

    def standalone_value(self, card: PlayerCard, markers: int = 0, game: Optional[Game] = None) -> float:
        mod = (game.rules.marker_value * markers) if (game and game.rules.hot_cold_markers) else 0
        return sum(self.row_value(r.pts, r.ast, r.reb) for r in (card.result(n + mod) for n in range(1, 21))) / 20

    # -- lineup ----------------------------------------------------------
    def choose_lineup(self, game: Game, side: Side, quarter: int) -> dict[str, PlayerCard]:
        players = side.all_players()
        ranked = sorted(players, key=lambda ps: -self.standalone_value(ps.card, ps.markers, game))
        pool = ranked[:8]
        best, best_val = None, -1e9
        for combo in itertools.permutations(pool, 5):
            if all(ps.card.can_play(pos) for ps, pos in zip(combo, POSITIONS)):
                val = sum(self.standalone_value(ps.card, ps.markers, game) for ps in combo)
                if val > best_val:
                    best, best_val = combo, val
        if best is None:  # fall back to full search
            for combo in itertools.permutations(players, 5):
                if all(ps.card.can_play(pos) for ps, pos in zip(combo, POSITIONS)):
                    best = combo
                    break
        if best is None:
            raise ValueError(f"{side.team.name}: no legal lineup")
        return {pos: ps.card for pos, ps in zip(POSITIONS, best)}

    # -- double team -----------------------------------------------------
    def _opp_ev(self, game: Game, side: Side, pos: str) -> float:
        """Expected value the opponent gets rolling at `pos` against `side`."""
        opp = game.other(side)
        return max(self.expected_roll_value(RollContext(game, opp, side, pos, stat))
                   for stat in ("speed", "power"))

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
            return (exp_ast, -self.standalone_value(card))

        # assist producers first (bank assists), stars last (spend them)
        return max(unused, key=key)

    def choose_stat(self, game: Game, side: Side, pos: str) -> str:
        opp = game.other(side)
        return max(("speed", "power"),
                   key=lambda s: self.expected_roll_value(RollContext(game, side, opp, pos, s)))

    def _remaining_rolls(self, game: Game, side: Side) -> int:
        this_q = sum(1 for ps in side.lineup.values() if not ps.used)
        return this_q + 5 * max(0, game.rules.quarters - game.quarter)

    def _budget(self, game: Game, side: Side) -> float:
        future = game.rules.draw_per_quarter * max(0, game.rules.quarters - game.quarter)
        cards = len(side.hand) + min(future, len(side.library))
        return cards / max(1, self._remaining_rolls(game, side))

    def _best_card(self, game: Game, ctx: RollContext, side: Side, kind: str) -> Optional[StrategyCard]:
        if not self.use_cards or not side.hand:
            return None
        sign = 1 if kind == "offense" else -1
        base = self.expected_roll_value(ctx)
        best, best_gain = None, 0.0
        seen = set()
        for card in side.hand:
            if card.kind != kind or card.name in seen:
                continue
            seen.add(card.name)
            if not requirement_met(card, ctx):
                continue
            if kind == "offense":
                ctx.off_card = card
            else:
                ctx.def_card = card
            gain = sign * (self.expected_roll_value(ctx) - base)
            if kind == "offense":
                ctx.off_card = None
            else:
                ctx.def_card = None
            if gain > best_gain:
                best, best_gain = card, gain
        if best is None:
            return None
        tau = max(0.0, 1.0 - self._budget(game, side)) * self.card_threshold
        return best if best_gain >= tau else None

    def choose_offense_card(self, game: Game, ctx: RollContext) -> Optional[StrategyCard]:
        return self._best_card(game, ctx, ctx.offense, "offense")

    def choose_defense_card(self, game: Game, ctx: RollContext) -> Optional[StrategyCard]:
        return self._best_card(game, ctx, ctx.defense, "defense")

    def choose_assists(self, game: Game, ctx: RollContext, natural: int) -> int:
        side = ctx.offense
        last_roll = self._remaining_rolls(game, side) <= 1
        bank = 0.0 if last_roll else self.assist_bank_value
        total = natural + ctx.roll_modifier()
        card = ctx.offense_player.card
        best_k, best_val = 0, -1e9
        for k in range(side.assists + 1):
            val = self.row_value(*ctx.adjust(card.result(total + k))) - bank * k
            if val > best_val + 1e-9:
                best_k, best_val = k, val
        return best_k
