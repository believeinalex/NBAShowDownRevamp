"""Core NBA Showdown game loop (2002 rules)."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol

from .cards import ADJACENT, POSITIONS, PlayerCard, Row
from .effects import Card, Mods, View, run_effects
from .rules import Rules


@dataclass(eq=False)
class PlayerState:
    card: PlayerCard
    markers: int = 0  # +n = n hot markers, -n = n cold markers
    used: bool = False
    benched_last_quarter: bool = False

    def add_marker(self, hot: bool) -> None:
        # an opposite marker removes one existing marker instead of stacking
        self.markers += 1 if hot else -1


@dataclass
class Team:
    name: str
    roster: list[PlayerCard]
    deck: list[Card] = field(default_factory=list)


@dataclass(eq=False)
class Side:
    team: Team
    bot: "Bot"
    lineup: dict[str, PlayerState] = field(default_factory=dict)
    bench: list[PlayerState] = field(default_factory=list)
    hand: list[Card] = field(default_factory=list)
    library: list[Card] = field(default_factory=list)
    discard: list[Card] = field(default_factory=list)
    assists: int = 0
    score: int = 0
    quarter_scores: list[int] = field(default_factory=list)
    double_team: Optional[tuple[str, str]] = None  # (helped_pos, helper_pos)
    # rest-of-quarter buffs: (applies_to(player_state) -> bool, +off Speed/Power, +def Speed/Power)
    quarter_buffs: list[tuple[Callable[[PlayerState], bool], int, int]] = field(default_factory=list)
    # per-game stat lines: card name -> [pts, ast, reb, rolls]
    box: dict[str, list[int]] = field(default_factory=dict)
    cards_played: list[str] = field(default_factory=list)
    cards_drawn: list[str] = field(default_factory=list)
    # analysis counters: off_turns, off_cards (turns with an offense card), def_turns, def_cards,
    # reb_pts, assists_spent, assists_earned, hot (markers gained), cold, empty_off (no cards in hand)
    stats: dict[str, int] = field(default_factory=lambda: dict.fromkeys(
        ("off_turns", "off_cards", "def_turns", "def_cards", "reb_pts", "assists_spent",
         "assists_earned", "hot", "cold", "empty_off", "empty_def", "max_assists"), 0))

    def draw(self, n: int) -> None:
        for _ in range(n):
            if not self.library:
                return
            card = self.library.pop()
            self.hand.append(card)
            self.cards_drawn.append(card.name)

    def all_players(self) -> list[PlayerState]:
        return list(self.lineup.values()) + self.bench

    def buff(self, ps: PlayerState, offense: bool) -> int:
        total = 0
        for applies, off, deff in self.quarter_buffs:
            if applies(ps):
                total += off if offense else deff
        return total


@dataclass
class RollContext:
    game: "Game"
    offense: Side
    defense: Side
    pos: str
    stat: str  # "speed" | "power"
    mods: Mods = field(default_factory=Mods)
    extra_cards: list[int] = field(default_factory=lambda: [0, 0])  # [offense, defense]
    pending_discard_cost: int = 0

    @property
    def offense_player(self) -> PlayerState:
        return self.offense.lineup[self.pos]

    @property
    def defense_player(self) -> PlayerState:
        return self.defense.lineup[self.pos]

    def off_stat(self, stat: Optional[str] = None) -> int:
        stat = stat or self.stat
        ps = self.offense_player
        value = getattr(ps.card, stat) + self.offense.buff(ps, offense=True)
        value += self.mods.off_speed if stat == "speed" else self.mods.off_power
        return max(1, value)

    def def_stat(self, stat: Optional[str] = None) -> int:
        stat = stat or self.stat
        ps = self.defense_player
        rules = self.game.rules
        value = getattr(ps.card, stat) + self.defense.buff(ps, offense=False)
        dt = self.defense.double_team
        if dt:
            helped, helper = dt
            if self.pos == helped:
                value += rules.double_team_helped_bonus
            elif self.pos == helper:
                value -= rules.double_team_helper_penalty
        value += self.mods.def_speed if stat == "speed" else self.mods.def_power
        return max(1, value)

    def matchup_bonus(self) -> int:
        return max(0, self.off_stat() - self.def_stat())

    def roll_modifier(self) -> int:
        """Everything added to the natural d20 on the scoring roll, except assists."""
        mod = self.matchup_bonus() + self.mods.roll_bonus
        if self.game.rules.hot_cold_markers:
            mod += self.game.rules.marker_value * self.offense_player.markers
        return mod

    def adjust(self, row: Row) -> tuple[int, int, int]:
        m = self.mods
        pts = 0 if m.zero_pts else max(0, row.pts + m.d_pts)
        return pts, max(0, row.ast + m.d_ast), max(0, row.reb + m.d_reb)


class Bot(Protocol):
    def choose_lineup(self, game: "Game", side: Side, quarter: int) -> dict[str, PlayerCard]: ...
    def choose_double_team(self, game: "Game", side: Side) -> Optional[tuple[str, str]]: ...
    def choose_scorer(self, game: "Game", side: Side) -> str: ...
    def choose_stat(self, game: "Game", side: Side, pos: str) -> str: ...
    def choose_card(self, game: "Game", ctx: RollContext, offense: bool) -> Optional[Card]: ...
    def choose_assists(self, game: "Game", ctx: RollContext, natural: int) -> int: ...
    def choose_discards(self, game: "Game", side: Side, n: int, exclude: Optional[Card]) -> list[Card]: ...
    def choose_brute_force(self, game: "Game", side: Side, max_discard: int, per_card: int) -> int: ...
    def choose_foul_shooter(self, game: "Game", side: Side) -> PlayerState: ...
    def choose_trade(self, game: "Game", ctx: RollContext, pts: int, ast: int, reb: int) -> bool: ...


@dataclass
class Handicap:
    """Experiment knobs (all zero in real games)."""
    start_assists: int = 0
    roll_bonus: int = 0  # added to every scoring roll
    reb_per_quarter: int = 0  # free rebounds at the start of each quarter


@dataclass
class GameResult:
    scores: tuple[int, int]
    quarter_scores: tuple[list[int], list[int]]
    overtimes: int
    box: tuple[dict, dict]
    cards_played: tuple[list[str], list[str]]
    cards_drawn: tuple[list[str], list[str]] = ([], [])
    stats: tuple[dict, dict] = ({}, {})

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
        self.handicaps = [Handicap(), Handicap()]
        # optional callback(game, ctx) before cards are played on each roll (analysis hook)
        self.observer = None

    # -- helpers used by effects -----------------------------------------
    def log(self, msg: str) -> None:
        if self.log_enabled:
            self.events.append(msg)

    def other(self, side: Side) -> Side:
        return self.sides[1] if side is self.sides[0] else self.sides[0]

    def d20(self) -> int:
        return self.rng.randint(1, 20)

    def add_points(self, side: Side, n: int, ps: Optional[PlayerState] = None, source: str = "") -> None:
        side.score += n
        if ps is not None and ps.card.name in side.box:
            side.box[ps.card.name][0] += n
        if source:
            self.log(f"    {side.team.name} +{n} ({source}{', ' + ps.card.name if ps else ''})")

    def give_marker(self, ps: PlayerState, hot: bool) -> None:
        if self.rules.hot_cold_markers:
            ps.add_marker(hot)

    def move_rebounds(self, side: Side, n: int) -> None:
        if self.rules.use_rebounds:
            end = len(self.rules.rebound_track) - 1  # the marker stops at the last space
            self.rebound_track += n if side is self.sides[0] else -n
            self.rebound_track = max(-end, min(end, self.rebound_track))

    def shot_check(self, ps: PlayerState, bonus: int, three: bool) -> tuple[int, bool]:
        natural = self.d20()
        total = natural + bonus + (ps.card.three_pt if three else 0)
        if self.rules.hot_cold_markers and self.rules.markers_on_shot_checks:
            total += self.rules.marker_value * ps.markers
        return natural, max(1, total) >= ps.card.shot_line

    def foul_shot(self, ps: PlayerState) -> tuple[int, bool]:
        return self.shot_check(ps, 10, False)

    # -- setup -----------------------------------------------------------
    def setup(self) -> None:
        for side in self.sides:
            side.library = list(side.team.deck)
            self.rng.shuffle(side.library)
            side.draw(self.rules.starting_hand)
            side.bench = [PlayerState(c) for c in side.team.roster]
            side.box = {c.name: [0, 0, 0, 0] for c in side.team.roster}
        for side, h in zip(self.sides, self.handicaps):
            side.assists = min(self.rules.assist_track_max, h.start_assists)

    def set_lineups(self, first: int) -> None:
        for i in (first, 1 - first):
            side = self.sides[i]
            if side.lineup and not self.rules.substitutions:
                continue
            last_bench = {ps.card.name for ps in side.bench} if self.quarter > 1 else set()
            pool = {p.card.name: p for p in side.all_players()}
            choice = side.bot.choose_lineup(self, side, self.quarter)
            assert set(choice) == set(POSITIONS), choice
            assert len({c.name for c in choice.values()}) == 5
            new_lineup = {}
            for pos, card in choice.items():
                assert card.can_play(pos), f"{card.name} can't play {pos}"
                new_lineup[pos] = pool[card.name]
            on_court = set(map(id, new_lineup.values()))
            for name, ps in pool.items():
                if id(ps) not in on_court:
                    ps.markers = 0  # benched players lose markers
                ps.benched_last_quarter = name in last_bench
            side.lineup = new_lineup
            side.bench = [ps for ps in pool.values() if id(ps) not in on_court]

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
            if q < self.rules.quarters:
                for side in self.sides:
                    side.draw(self.rules.draw_per_quarter)
            first = 1 - first
            if q >= self.rules.quarters:
                a, b = self.sides[0].score, self.sides[1].score
                if a != b or overtimes >= self.rules.max_overtimes:
                    break
                overtimes += 1
        s0, s1 = self.sides
        return GameResult((s0.score, s1.score), (s0.quarter_scores, s1.quarter_scores), overtimes,
                          (s0.box, s1.box), (s0.cards_played, s1.cards_played),
                          (s0.cards_drawn, s1.cards_drawn), (s0.stats, s1.stats))

    def play_quarter(self, first: int) -> None:
        self.set_lineups(first)
        for side in self.sides:
            for ps in side.lineup.values():
                ps.used = False
            side.double_team = None
            side.quarter_buffs = []
        if self.rules.double_teams:
            for i in (first, 1 - first):
                dt = self.sides[i].bot.choose_double_team(self, self.sides[i])
                if dt:
                    helped, helper = dt
                    assert helper in ADJACENT[helped]
                    self.sides[i].double_team = dt
        start_scores = [s.score for s in self.sides]
        self.rebound_track = 0
        for side, h in zip(self.sides, self.handicaps):
            if h.reb_per_quarter:
                self.move_rebounds(side, h.reb_per_quarter)
        turn = first
        for _ in range(10):
            side = self.sides[turn]
            if all(ps.used for ps in side.lineup.values()):
                turn = 1 - turn
                side = self.sides[turn]
            self.take_turn(side)
            turn = 1 - turn
        if self.rules.use_rebounds and self.rebound_track != 0:
            winner = self.sides[0] if self.rebound_track > 0 else self.sides[1]
            pts = self.rules.rebound_points(self.rebound_track)
            winner.score += pts
            winner.stats["reb_pts"] += pts
            self.log(f"Q{self.quarter} rebounds: {winner.team.name} +{pts}")
        for i, side in enumerate(self.sides):
            side.quarter_scores.append(side.score - start_scores[i])

    def play_card(self, side: Side, card: Card, ctx: RollContext, offense: bool) -> None:
        view = View(ctx, offense)
        assert card in side.hand, card.name
        assert card.kind == ("offense" if offense else "defense"), card.name
        assert card.can_play(view), card.name
        side.hand.remove(card)
        side.discard.append(card)
        if card.discard_cost:
            for c in side.bot.choose_discards(self, side, card.discard_cost, exclude=None):
                side.hand.remove(c)
                side.discard.append(c)
        side.cards_played.append(card.name)
        self.log(f"    {side.team.name} plays {card.name}")
        run_effects(card.effects, view)

    def take_turn(self, side: Side) -> None:
        opp = self.other(side)
        pos = side.bot.choose_scorer(self, side)
        player = side.lineup[pos]
        assert not player.used
        stat = side.bot.choose_stat(self, side, pos)
        ctx = RollContext(self, side, opp, pos, stat)
        self.log(f"Q{self.quarter} {side.team.name} {player.card.name} ({pos}, {stat}) "
                 f"vs {ctx.defense_player.card.name}")

        if self.observer is not None:
            self.observer(self, ctx)
        ctx.mods.roll_bonus += self.handicaps[self.sides.index(side)].roll_bonus

        allowed = [1, 1]  # cards the offense / defense may play on this roll
        side.stats["off_turns"] += 1
        opp.stats["def_turns"] += 1
        side.stats["empty_off"] += not side.hand
        opp.stats["empty_def"] += not opp.hand
        for who, s in ((0, side), (1, opp)):
            first = True
            while allowed[who] > 0:
                card = s.bot.choose_card(self, ctx, offense=(who == 0))
                allowed[who] -= 1
                if card is None:
                    break
                if first:
                    s.stats["off_cards" if who == 0 else "def_cards"] += 1
                    first = False
                self.play_card(s, card, ctx, offense=(who == 0))
                allowed[who] += ctx.extra_cards[who]
                ctx.extra_cards[who] = 0

        natural = self.d20()
        total = natural + ctx.roll_modifier()
        spend = 0
        if self.rules.use_assists and side.assists:
            spend = max(0, min(side.assists, side.bot.choose_assists(self, ctx, natural)))
            side.assists -= spend
            side.stats["assists_spent"] += spend
        total += spend
        row = player.card.result(total)
        pts, ast, reb = ctx.adjust(row)
        if ctx.mods.trade_reb_for_ast and reb > 0 and side.bot.choose_trade(self, ctx, pts, ast, reb):
            reb -= 1
            ast += 2

        if self.rules.hot_cold_markers:
            if natural in self.rules.hot_naturals:
                player.add_marker(True)
                side.stats["hot"] += 1
            elif natural in self.rules.cold_naturals:
                player.add_marker(False)
                side.stats["cold"] += 1

        side.score += pts
        if self.rules.use_assists:
            side.assists = min(self.rules.assist_track_max, side.assists + ast)
            side.stats["assists_earned"] += ast
            side.stats["max_assists"] = max(side.stats["max_assists"], side.assists)
        self.move_rebounds(side, reb)
        box = side.box[player.card.name]
        box[0] += pts
        box[1] += ast
        box[2] += reb
        box[3] += 1
        player.used = True
        self.log(f"    roll {natural} total {total} (assists spent {spend}) -> {pts}p {ast}a {reb}r")
