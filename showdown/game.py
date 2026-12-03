"""Core NBA Showdown game loop (2002 rules)."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional, Protocol

from .cards import ADJACENT, POSITIONS, PlayerCard, Row
from .rules import Rules
from .strategy import StrategyCard, requirement_met


@dataclass
class PlayerState:
    card: PlayerCard
    markers: int = 0  # +n = n hot markers, -n = n cold markers
    used: bool = False

    def add_marker(self, hot: bool) -> None:
        # opposite marker cancels one existing marker instead of stacking
        self.markers += 1 if hot else -1


@dataclass
class Team:
    name: str
    roster: list[PlayerCard]
    deck: list[StrategyCard] = field(default_factory=list)


@dataclass
class Side:
    team: Team
    bot: "Bot"
    lineup: dict[str, PlayerState] = field(default_factory=dict)
    bench: list[PlayerState] = field(default_factory=list)
    hand: list[StrategyCard] = field(default_factory=list)
    library: list[StrategyCard] = field(default_factory=list)
    discard: list[StrategyCard] = field(default_factory=list)
    assists: int = 0
    score: int = 0
    quarter_scores: list[int] = field(default_factory=list)
    double_team: Optional[tuple[str, str]] = None  # (helped_pos, helper_pos)
    # per-game stat lines for analysis: card name -> [pts, ast, reb, rolls]
    box: dict[str, list[int]] = field(default_factory=dict)

    def draw(self, n: int) -> None:
        for _ in range(n):
            if not self.library:
                return
            self.hand.append(self.library.pop())

    def all_players(self) -> list[PlayerState]:
        return list(self.lineup.values()) + self.bench


@dataclass
class RollContext:
    game: "Game"
    offense: Side
    defense: Side
    pos: str
    stat: str  # "speed" | "power"
    off_card: Optional[StrategyCard] = None
    def_card: Optional[StrategyCard] = None

    @property
    def offense_player(self) -> PlayerState:
        return self.offense.lineup[self.pos]

    @property
    def defense_player(self) -> PlayerState:
        return self.defense.lineup[self.pos]

    def off_stat_base(self, stat: str) -> int:
        return getattr(self.offense_player.card, stat)

    def def_stat_base(self, stat: str) -> int:
        """Defender's stat including double-team modifiers (defense only)."""
        value = getattr(self.defense_player.card, stat)
        dt = self.defense.double_team
        rules = self.game.rules
        if dt:
            helped, helper = dt
            if self.pos == helped:
                value += rules.double_team_helped_bonus
            elif self.pos == helper:
                value -= rules.double_team_helper_penalty
        return value

    def cards(self) -> list[StrategyCard]:
        return [c for c in (self.off_card, self.def_card) if c is not None]

    def off_stat(self) -> int:
        bonus = sum(c.off_speed if self.stat == "speed" else c.off_power for c in self.cards())
        return max(1, self.off_stat_base(self.stat) + bonus)

    def def_stat(self) -> int:
        bonus = sum(c.def_speed if self.stat == "speed" else c.def_power for c in self.cards())
        return max(1, self.def_stat_base(self.stat) + bonus)

    def matchup_bonus(self) -> int:
        return max(0, self.off_stat() - self.def_stat())

    def roll_modifier(self) -> int:
        """Everything added to the natural d20 on the scoring roll, except assists."""
        mod = self.matchup_bonus() + sum(c.roll_bonus for c in self.cards())
        if self.game.rules.hot_cold_markers:
            mod += self.game.rules.marker_value * self.offense_player.markers
        return mod

    def adjust(self, row: Row) -> tuple[int, int, int]:
        pts = row.pts + sum(c.d_pts for c in self.cards())
        ast = row.ast + sum(c.d_ast for c in self.cards())
        reb = row.reb + sum(c.d_reb for c in self.cards())
        return max(0, pts), max(0, ast), max(0, reb)


class Bot(Protocol):
    def choose_lineup(self, game: "Game", side: Side, quarter: int) -> dict[str, PlayerCard]: ...
    def choose_double_team(self, game: "Game", side: Side) -> Optional[tuple[str, str]]: ...
    def choose_scorer(self, game: "Game", side: Side) -> str: ...
    def choose_stat(self, game: "Game", side: Side, pos: str) -> str: ...
    def choose_offense_card(self, game: "Game", ctx: RollContext) -> Optional[StrategyCard]: ...
    def choose_defense_card(self, game: "Game", ctx: RollContext) -> Optional[StrategyCard]: ...
    def choose_assists(self, game: "Game", ctx: RollContext, natural: int) -> int: ...


@dataclass
class GameResult:
    scores: tuple[int, int]
    quarter_scores: tuple[list[int], list[int]]
    overtimes: int
    box: tuple[dict, dict]

    @property
    def winner(self) -> Optional[int]:
        a, b = self.scores
        return 0 if a > b else 1 if b > a else None


class Game:
    def __init__(self, team_a: Team, bot_a: Bot, team_b: Team, bot_b: Bot,
                 rules: Rules = Rules(), rng: Optional[random.Random] = None, log: bool = False):
        self.rules = rules
        self.rng = rng or random.Random()
        self.sides = [Side(team_a, bot_a), Side(team_b, bot_b)]
        self.rebound_track = 0  # + toward side 0, - toward side 1
        self.quarter = 0
        self.log_enabled = log
        self.events: list[str] = []
        self.rolls_left: list[int] = [0, 0]

    # -- helpers ---------------------------------------------------------
    def log(self, msg: str) -> None:
        if self.log_enabled:
            self.events.append(msg)

    def other(self, side: Side) -> Side:
        return self.sides[1] if side is self.sides[0] else self.sides[0]

    def index(self, side: Side) -> int:
        return 0 if side is self.sides[0] else 1

    def d20(self) -> int:
        return self.rng.randint(1, 20)

    # -- setup -----------------------------------------------------------
    def setup(self) -> None:
        for side in self.sides:
            side.library = list(side.team.deck)
            self.rng.shuffle(side.library)
            side.draw(self.rules.starting_hand)
            side.bench = [PlayerState(c) for c in side.team.roster]
            side.box = {c.name: [0, 0, 0, 0] for c in side.team.roster}

    def set_lineups(self, first: int) -> None:
        for i in (first, 1 - first):
            side = self.sides[i]
            pool = {p.card.name: p for p in side.all_players()}
            choice = side.bot.choose_lineup(self, side, self.quarter)
            if not self.rules.substitutions and side.lineup:
                continue
            assert set(choice) == set(POSITIONS), choice
            names = [c.name for c in choice.values()]
            assert len(set(names)) == 5, names
            new_lineup = {}
            for pos, card in choice.items():
                assert card.can_play(pos), f"{card.name} can't play {pos}"
                new_lineup[pos] = pool[card.name]
            for name, ps in pool.items():
                if ps not in new_lineup.values():
                    ps.markers = 0  # benched players lose markers
            side.lineup = new_lineup
            side.bench = [ps for ps in pool.values() if ps not in new_lineup.values()]

    # -- main loop -------------------------------------------------------
    def play(self) -> GameResult:
        self.setup()
        first = self.rng.randint(0, 1)
        overtimes = 0
        q = 0
        while True:
            q += 1
            self.quarter = q
            self.play_quarter(first)
            regulation_over = q >= self.rules.quarters
            if q < self.rules.quarters:
                for side in self.sides:
                    side.draw(self.rules.draw_per_quarter)
            first = 1 - first
            if regulation_over:
                a, b = self.sides[0].score, self.sides[1].score
                if a != b or overtimes >= self.rules.max_overtimes:
                    break
                overtimes += 1
        s0, s1 = self.sides
        return GameResult((s0.score, s1.score), (s0.quarter_scores, s1.quarter_scores), overtimes,
                          (s0.box, s1.box))

    def play_quarter(self, first: int) -> None:
        self.set_lineups(first)
        for side in self.sides:
            for ps in side.lineup.values():
                ps.used = False
            side.double_team = None
        if self.rules.double_teams:
            for i in (first, 1 - first):
                dt = self.sides[i].bot.choose_double_team(self, self.sides[i])
                if dt:
                    helped, helper = dt
                    assert helper in ADJACENT[helped]
                    self.sides[i].double_team = dt
        start_scores = [s.score for s in self.sides]
        self.rebound_track = 0
        turn = first
        for _ in range(10):
            side = self.sides[turn]
            if all(ps.used for ps in side.lineup.values()):
                turn = 1 - turn
                side = self.sides[turn]
            self.take_turn(side)
            turn = 1 - turn
        # rebounds
        if self.rules.use_rebounds and self.rebound_track != 0:
            winner = self.sides[0] if self.rebound_track > 0 else self.sides[1]
            pts = self.rules.rebound_points(self.rebound_track)
            winner.score += pts
            self.log(f"Q{self.quarter} rebounds: {winner.team.name} +{pts}")
        for i, side in enumerate(self.sides):
            side.quarter_scores.append(side.score - start_scores[i])

    def take_turn(self, side: Side) -> None:
        opp = self.other(side)
        pos = side.bot.choose_scorer(self, side)
        player = side.lineup[pos]
        assert not player.used
        stat = side.bot.choose_stat(self, side, pos)
        ctx = RollContext(self, side, opp, pos, stat)

        card = side.bot.choose_offense_card(self, ctx)
        if card is not None:
            assert card.kind == "offense" and card in side.hand and requirement_met(card, ctx)
            side.hand.remove(card)
            side.discard.append(card)
            ctx.off_card = card
        card = opp.bot.choose_defense_card(self, ctx)
        if card is not None:
            assert card.kind == "defense" and card in opp.hand and requirement_met(card, ctx)
            opp.hand.remove(card)
            opp.discard.append(card)
            ctx.def_card = card

        natural = self.d20()
        total = natural + ctx.roll_modifier()
        spend = 0
        if self.rules.use_assists and side.assists:
            spend = max(0, min(side.assists, side.bot.choose_assists(self, ctx, natural)))
            side.assists -= spend
        total += spend
        row = player.card.result(total)
        pts, ast, reb = ctx.adjust(row)

        # extra shot checks / foul shots from cards
        for c in ctx.cards():
            if c.shot_check:
                pts += self.shot_check(player, c.shot_check.bonus, c.shot_check.points, c.shot_check.uses_3pt)
            for _ in range(c.foul_shots):
                pts += self.shot_check(player, 10, 1, False)

        if self.rules.hot_cold_markers:
            if natural in self.rules.hot_naturals:
                player.add_marker(True)
            elif natural in self.rules.cold_naturals:
                player.add_marker(False)

        side.score += pts
        if self.rules.use_assists:
            side.assists = min(self.rules.assist_track_max, side.assists + ast)
        if self.rules.use_rebounds:
            self.rebound_track += reb if side is self.sides[0] else -reb
        box = side.box[player.card.name]
        box[0] += pts; box[1] += ast; box[2] += reb; box[3] += 1
        player.used = True
        self.log(f"Q{self.quarter} {side.team.name} {player.card.name} {stat} nat {natural} "
                 f"total {total} (assists {spend}) -> {pts}p {ast}a {reb}r"
                 + (f" [{ctx.off_card.name}]" if ctx.off_card else "")
                 + (f" vs [{ctx.def_card.name}]" if ctx.def_card else ""))

    def shot_check(self, player: PlayerState, bonus: int, points: int, three: bool) -> int:
        total = self.d20() + bonus
        if three:
            total += player.card.three_pt
        if self.rules.hot_cold_markers and self.rules.markers_on_shot_checks:
            total += self.rules.marker_value * player.markers
        return points if max(1, total) >= player.card.shot_line else 0
