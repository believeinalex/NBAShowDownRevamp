"""Composable strategy-card effects.

A card is a list of effects. Every effect can:
  * `modify(mods)`   change this scoring roll (stat mods, roll bonus, result
                     adjustments), deterministic, used both when playing and
                     when bots estimate value;
  * `execute(view)`  do something to the game right now (score, markers,
                     shot checks, draw/discard, ...);
  * `value(bot, view)` estimate what `execute` is worth to the card's owner.

`Branch` rolls a die and picks a sub-list of effects; bots enumerate its
outcomes exactly.

Terminology follows the cards: "this player" is the player the card is
played on (the scorer for offense cards, the defender for defense cards);
"the opposing player" is the one across from him.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Callable, Optional, Sequence

if TYPE_CHECKING:  # pragma: no cover
    from .game import Game, PlayerState, RollContext, Side


# ---------------------------------------------------------------------------
# Per-roll modifiers
# ---------------------------------------------------------------------------
@dataclass
class Mods:
    off_speed: int = 0
    off_power: int = 0
    def_speed: int = 0
    def_power: int = 0
    roll_bonus: int = 0
    # adjustments to the chart result of the scoring roll (floored at 0)
    d_pts: int = 0
    d_ast: int = 0
    d_reb: int = 0
    zero_pts: bool = False
    trade_reb_for_ast: bool = False

    def copy(self) -> "Mods":
        return replace(self)


# ---------------------------------------------------------------------------
# A view of a roll from one card owner's perspective
# ---------------------------------------------------------------------------
class View:
    def __init__(self, ctx: "RollContext", owner_is_offense: bool):
        self.ctx = ctx
        self.game: "Game" = ctx.game
        self.is_offense = owner_is_offense

    @property
    def owner(self) -> "Side":
        return self.ctx.offense if self.is_offense else self.ctx.defense

    @property
    def opponent(self) -> "Side":
        return self.ctx.defense if self.is_offense else self.ctx.offense

    @property
    def me(self) -> "PlayerState":
        return self.ctx.offense_player if self.is_offense else self.ctx.defense_player

    @property
    def opp(self) -> "PlayerState":
        return self.ctx.defense_player if self.is_offense else self.ctx.offense_player

    def player(self, who: str) -> "PlayerState":
        return self.me if who == "this" else self.opp

    def side_of(self, who: str) -> "Side":
        return self.owner if who == "this" else self.opponent

    def my_stat(self, stat: str) -> int:
        return self.ctx.off_stat(stat) if self.is_offense else self.ctx.def_stat(stat)

    def opp_stat(self, stat: str) -> int:
        return self.ctx.def_stat(stat) if self.is_offense else self.ctx.off_stat(stat)

    def sign(self, who: str) -> int:
        """+1 if good things for `who` are good for the owner."""
        return 1 if who == "this" else -1


# ---------------------------------------------------------------------------
# Effects
# ---------------------------------------------------------------------------
class Effect:
    def modify(self, mods: Mods) -> None:
        pass

    def execute(self, view: View) -> None:
        pass

    def value(self, bot, view: View) -> float:
        return 0.0


@dataclass
class StatMod(Effect):
    """Stat change for this roll. role: 'off' (the scorer) or 'def' (the defender)."""
    role: str
    speed: int = 0
    power: int = 0

    def modify(self, mods: Mods) -> None:
        if self.role == "off":
            mods.off_speed += self.speed
            mods.off_power += self.power
        else:
            mods.def_speed += self.speed
            mods.def_power += self.power


@dataclass
class RollBonus(Effect):
    n: int

    def modify(self, mods: Mods) -> None:
        mods.roll_bonus += self.n


@dataclass
class Adjust(Effect):
    """Change the scoring roll's chart result (pts/ast/reb, floored at 0)."""
    pts: int = 0
    ast: int = 0
    reb: int = 0

    def modify(self, mods: Mods) -> None:
        mods.d_pts += self.pts
        mods.d_ast += self.ast
        mods.d_reb += self.reb


@dataclass
class ZeroPoints(Effect):
    """The scorer gets no points from his scoring roll (keeps AST/REB)."""

    def modify(self, mods: Mods) -> None:
        mods.zero_pts = True


@dataclass
class TradeRebForAst(Effect):
    """After the roll, may trade 1 rebound for 2 assists."""

    def modify(self, mods: Mods) -> None:
        mods.trade_reb_for_ast = True

    def value(self, bot, view: View) -> float:
        return bot.trade_reb_value(view)


@dataclass
class Score(Effect):
    who: str  # 'this' | 'opposing'
    n: int

    def execute(self, view: View) -> None:
        view.game.add_points(view.side_of(self.who), self.n, view.player(self.who), source="card")

    def value(self, bot, view: View) -> float:
        return view.sign(self.who) * self.n


@dataclass
class GiveMarker(Effect):
    who: str
    hot: bool
    n: int = 1

    def execute(self, view: View) -> None:
        for _ in range(self.n):
            view.game.give_marker(view.player(self.who), self.hot)

    def value(self, bot, view: View) -> float:
        side = view.side_of(self.who)
        return view.sign(self.who) * self.n * bot.marker_value(view.game, side, view.player(self.who), self.hot)


@dataclass
class TeamHotMarkers(Effect):
    """Give each of your players (on the court) a hot marker."""

    def execute(self, view: View) -> None:
        for ps in view.owner.lineup.values():
            view.game.give_marker(ps, True)

    def value(self, bot, view: View) -> float:
        return sum(bot.marker_value(view.game, view.owner, ps, True) for ps in view.owner.lineup.values())


@dataclass
class ShotCheck(Effect):
    who: str
    bonus: int
    points: int
    three: bool = False
    cold_naturals: tuple[int, ...] = ()
    hot_naturals: tuple[int, ...] = ()
    on_make: Sequence[Effect] = ()
    on_miss: Sequence[Effect] = ()

    def execute(self, view: View) -> None:
        ps = view.player(self.who)
        natural, made = view.game.shot_check(ps, self.bonus, self.three)
        if made:
            view.game.add_points(view.side_of(self.who), self.points, ps, source="shot")
        if natural in self.cold_naturals:
            view.game.give_marker(ps, False)
        elif natural in self.hot_naturals:
            view.game.give_marker(ps, True)
        for e in (self.on_make if made else self.on_miss):
            e.execute(view)

    def value(self, bot, view: View) -> float:
        ps = view.player(self.who)
        p = bot.shot_probability(view.game, ps, self.bonus, self.three)
        side = view.side_of(self.who)
        v = view.sign(self.who) * p * self.points
        if self.cold_naturals:
            v += view.sign(self.who) * len(self.cold_naturals) / 20 * bot.marker_value(view.game, side, ps, False)
        if self.hot_naturals:
            v += view.sign(self.who) * len(self.hot_naturals) / 20 * bot.marker_value(view.game, side, ps, True)
        v += p * sum(e.value(bot, view) for e in self.on_make)
        v += (1 - p) * sum(e.value(bot, view) for e in self.on_miss)
        return v


@dataclass
class FoulShots(Effect):
    who: str
    n: int
    cold_on_miss: bool = False

    def execute(self, view: View) -> None:
        ps = view.player(self.who)
        for _ in range(self.n):
            _, made = view.game.foul_shot(ps)
            if made:
                view.game.add_points(view.side_of(self.who), 1, ps, source="foul")
            elif self.cold_on_miss:
                view.game.give_marker(ps, False)

    def value(self, bot, view: View) -> float:
        ps = view.player(self.who)
        p = bot.shot_probability(view.game, ps, 10, False)
        v = view.sign(self.who) * self.n * p
        if self.cold_on_miss:
            v += view.sign(self.who) * self.n * (1 - p) * bot.marker_value(view.game, view.side_of(self.who), ps,
                                                                           False)
        return v


@dataclass
class OpponentFoulShot(Effect):
    """Your opponent chooses one of his players; he takes 1 foul shot and gets a cold marker if he misses."""

    def execute(self, view: View) -> None:
        opp_side = view.opponent
        ps = opp_side.bot.choose_foul_shooter(view.game, opp_side)
        _, made = view.game.foul_shot(ps)
        if made:
            view.game.add_points(opp_side, 1, ps, source="foul")
        else:
            view.game.give_marker(ps, False)

    def value(self, bot, view: View) -> float:
        opp_side = view.opponent
        best = None
        for ps in opp_side.lineup.values():
            p = bot.shot_probability(view.game, ps, 10, False)
            v_opp = p + (1 - p) * bot.marker_value(view.game, opp_side, ps, False)
            best = v_opp if best is None else max(best, v_opp)
        return -(best or 0.0)


@dataclass
class LoseAssists(Effect):
    team: str  # 'opposing' | 'yours'
    n: int
    min_have: int = 0

    def _side(self, view: View) -> "Side":
        return view.opponent if self.team == "opposing" else view.owner

    def execute(self, view: View) -> None:
        side = self._side(view)
        if side.assists >= max(1, self.min_have):
            side.assists = max(0, side.assists - self.n)

    def value(self, bot, view: View) -> float:
        side = self._side(view)
        if side.assists < max(1, self.min_have):
            return 0.0
        lost = min(self.n, side.assists) * bot.assist_bank_value
        return lost if self.team == "opposing" else -lost


@dataclass
class Rebound(Effect):
    """Move the rebound marker toward the card's owner."""
    n: int = 1

    def execute(self, view: View) -> None:
        view.game.move_rebounds(view.owner, self.n)

    def value(self, bot, view: View) -> float:
        return self.n * bot.w_reb


@dataclass
class DrawDiscard(Effect):
    draw: int
    discard: int = 0

    def execute(self, view: View) -> None:
        view.owner.draw(self.draw)
        if self.discard:
            for c in view.owner.bot.choose_discards(view.game, view.owner, self.discard, exclude=None):
                view.owner.hand.remove(c)
                view.owner.discard.append(c)

    def value(self, bot, view: View) -> float:
        drawable = min(self.draw, len(view.owner.library))
        return bot.card_value * (drawable - self.discard) + bot.filter_value * min(drawable, self.discard)


@dataclass
class ExtraCard(Effect):
    """You may play an additional card on this player."""

    def execute(self, view: View) -> None:
        view.ctx.extra_cards[0 if view.is_offense else 1] += 1

    def value(self, bot, view: View) -> float:
        return bot.extra_card_value


@dataclass
class QuarterBuff(Effect):
    """For the rest of the quarter, your players get +n Speed and +n Power on offense / defense.

    scope: 'all', 'others' (everyone except this player), or 'filter' (players matching `only`).
    """
    scope: str
    off: int = 0
    deff: int = 0
    only: Optional[Callable[["PlayerState"], bool]] = None
    only_view: Optional[Callable[[View], Callable[["PlayerState"], bool]]] = None  # filter fixed at play time

    def _applies(self, view: View) -> Callable[["PlayerState"], bool]:
        if self.scope == "filter" and self.only_view is not None:
            return self.only_view(view)
        if self.scope == "others":
            me = view.me
            return lambda ps: ps is not me
        if self.scope == "filter" and self.only is not None:
            return self.only
        return lambda ps: True

    def execute(self, view: View) -> None:
        view.owner.quarter_buffs.append((self._applies(view), self.off, self.deff))

    def value(self, bot, view: View) -> float:
        applies = self._applies(view)
        # buffs take effect immediately, so the roll being resolved counts too
        my_rolls = sum(1 for ps in view.owner.lineup.values() if not ps.used and applies(ps))
        opp_rolls = sum(1 for ps in view.opponent.lineup.values() if not ps.used)
        if self.deff and self.scope != "all":
            # defensive buffs only help when a covered player is the one defending
            covered = sum(1 for ps in view.owner.lineup.values() if applies(ps)) / 5
            opp_rolls *= covered
        return bot.stat_point_value * (self.off * my_rolls + self.deff * opp_rolls)


@dataclass
class DoubleTeamRelief(Effect):
    """This (helping) defender's double-team penalty becomes -n instead of the normal penalty."""
    penalty: int = 1

    def modify(self, mods: Mods) -> None:
        pass  # applied via execute because it depends on the rules' penalty

    def execute(self, view: View) -> None:
        relief = view.game.rules.double_team_helper_penalty - self.penalty
        view.ctx.mods.def_speed += relief
        view.ctx.mods.def_power += relief

    def value(self, bot, view: View) -> float:
        relief = view.game.rules.double_team_helper_penalty - self.penalty
        saved = view.ctx.mods
        trial = saved.copy()
        trial.def_speed += relief
        trial.def_power += relief
        base = bot.expected_roll_value(view.ctx)
        view.ctx.mods = trial
        after = bot.expected_roll_value(view.ctx)
        view.ctx.mods = saved
        return base - after  # owner is the defense


@dataclass
class BruteForce(Effect):
    """Discard up to `max_discard` other cards; this player scores `per_card` points per card."""
    max_discard: int = 3
    per_card: int = 2

    def execute(self, view: View) -> None:
        k = view.owner.bot.choose_brute_force(view.game, view.owner, self.max_discard, self.per_card)
        k = min(k, len(view.owner.hand), self.max_discard)
        if k:
            for c in view.owner.bot.choose_discards(view.game, view.owner, k, exclude=None):
                view.owner.hand.remove(c)
                view.owner.discard.append(c)
            view.game.add_points(view.owner, self.per_card * k, view.me, source="card")

    def value(self, bot, view: View) -> float:
        others = len(view.owner.hand) - 1 - view.ctx.pending_discard_cost
        k = min(self.max_discard, max(0, others))
        gain = self.per_card - bot.card_value
        return k * gain if gain > 0 else 0.0


@dataclass
class Branch(Effect):
    """Roll a die; each (lo, hi) range maps to a list of effects."""
    outcomes: Sequence[tuple[int, int, Sequence[Effect]]]

    def pick(self, roll: int) -> Sequence[Effect]:
        for lo, hi, effects in self.outcomes:
            if lo <= roll <= hi:
                return effects
        raise ValueError(f"no branch for roll {roll}")


# ---------------------------------------------------------------------------
# Effects added for the new set
# ---------------------------------------------------------------------------
@dataclass
class If(Effect):
    """Apply `effects` only if `cond(view)` holds when the card is played."""
    cond: Callable[[View], bool]
    effects: Sequence[Effect]


@dataclass
class GainAssists(Effect):
    """Add assists to your Assist Track (or remove from the opponent's with n<0 via LoseAssists)."""
    n: int

    def execute(self, view: View) -> None:
        if view.game.rules.use_assists:
            view.owner.assists = min(view.game.rules.assist_track_max, view.owner.assists + self.n)

    def value(self, bot, view: View) -> float:
        room = view.game.rules.assist_track_max - view.owner.assists
        return min(self.n, max(0, room)) * bot.assist_bank_value


@dataclass
class RollBonusFor(Effect):
    """+1 to the scoring roll per unit of `count(view)` (capped). Counted when played."""
    count: Callable[[View], int]
    per: int = 1
    cap: int = 99

    def execute(self, view: View) -> None:
        pass  # applied through modify_with_view

    def modify_with_view(self, mods: Mods, view: View) -> None:
        mods.roll_bonus += min(self.cap, self.count(view)) * self.per


@dataclass
class ScoreFor(Effect):
    """This player scores `per` points per unit of `count(view)` (capped)."""
    count: Callable[[View], int]
    per: int = 1
    cap: int = 99

    def _n(self, view: View) -> int:
        return min(self.cap, self.count(view)) * self.per

    def execute(self, view: View) -> None:
        n = self._n(view)
        if n:
            view.game.add_points(view.owner, n, view.me, source="card")

    def value(self, bot, view: View) -> float:
        return float(self._n(view))


@dataclass
class Cleanse(Effect):
    """Remove all cold markers from this player."""

    def execute(self, view: View) -> None:
        if view.me.markers < 0:
            view.me.markers = 0

    def value(self, bot, view: View) -> float:
        v = 0.0
        for _ in range(max(0, -view.me.markers)):
            v -= bot.marker_value(view.game, view.owner, view.me, False)
        return v


@dataclass
class CoolTeam(Effect):
    """Each opposing player on the court with a hot marker gets a cold marker."""

    def execute(self, view: View) -> None:
        for ps in view.opponent.lineup.values():
            if ps.markers > 0:
                view.game.give_marker(ps, False)

    def value(self, bot, view: View) -> float:
        return -sum(bot.marker_value(view.game, view.opponent, ps, False)
                    for ps in view.opponent.lineup.values() if ps.markers > 0)


# ---------------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------------
Condition = Callable[[View], bool]


@dataclass
class Card:
    num: str
    name: str
    kind: str  # 'offense' | 'defense'
    effects: Sequence[Effect]
    keyword: str = ""
    text: str = ""
    requires: Optional[Condition] = None
    discard_cost: int = 0
    note: str = ""  # e.g. assumptions about incomplete source text
    lane: str = ""  # new set: archetype lane
    rarity: str = ""  # new set: C / U / R

    def __hash__(self) -> int:
        return id(self)

    def __eq__(self, other) -> bool:
        return self is other

    def can_play(self, view: View) -> bool:
        if len(view.owner.hand) - 1 < self.discard_cost:
            return False
        return self.requires is None or bool(self.requires(view))

    def bundles(self, view: Optional[View] = None) -> list[tuple[float, list[Effect]]]:
        """Enumerate (probability, flat effect list) over all Branch outcomes.

        `If` effects are resolved against `view` (dropped if no view is given).
        """
        return _bundles(self.effects, view)


def _bundles(effects: Sequence[Effect], view: Optional[View]) -> list[tuple[float, list[Effect]]]:
    results: list[tuple[float, list[Effect]]] = [(1.0, [])]
    for e in effects:
        if isinstance(e, Branch):
            new = []
            for p, acc in results:
                for lo, hi, sub in e.outcomes:
                    q = (hi - lo + 1) / 20
                    for p2, flat in _bundles(sub, view):
                        new.append((p * q * p2, acc + flat))
            results = new
        elif isinstance(e, If):
            if view is not None and e.cond(view):
                sub_bundles = _bundles(e.effects, view)
                results = [(p * p2, acc + flat) for p, acc in results for p2, flat in sub_bundles]
        else:
            results = [(p, acc + [e]) for p, acc in results]
    return results


def apply_mods(effects: Sequence[Effect], mods: Mods, view: View) -> None:
    """Apply the roll-modifying part of a flat effect list."""
    for e in effects:
        e.modify(mods)
        if isinstance(e, RollBonusFor):
            e.modify_with_view(mods, view)


def run_effects(effects: Sequence[Effect], view: View) -> None:
    """Resolve a card's effects in order (rolling dice for branches)."""
    for e in effects:
        if isinstance(e, Branch):
            run_effects(e.pick(view.game.d20()), view)
        elif isinstance(e, If):
            if e.cond(view):
                run_effects(e.effects, view)
        else:
            e.modify(view.ctx.mods)
            if isinstance(e, RollBonusFor):
                e.modify_with_view(view.ctx.mods, view)
            e.execute(view)
