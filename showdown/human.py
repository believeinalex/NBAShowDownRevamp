"""A human player for the engine, by replay.

The engine is synchronous and deterministic: every die roll comes from `game.rng`, and
HeuristicBot has no randomness of its own. So a human is a Bot that answers from a list of
decisions made so far; when the list runs out it raises NeedDecision describing the choice
(legal options, game state, a hint from HeuristicBot). The caller shows it, appends the
answer, and replays the game from the start with the same seed.

Decisions are JSON-friendly [kind, value] pairs:
  lineup        {pos: player name}
  double_team   [helped_pos, helper_pos] or None
  scorer        pos
  stat          "speed" | "power"
  card          card name or None
  assists       int
  discards      [card name, ...]
  brute_force   int
  foul_shooter  pos
  trade         bool
"""
from __future__ import annotations

import random
from typing import Any, Optional

from .bots import HeuristicBot
from .cards import ADJACENT, POSITIONS, PlayerCard
from .effects import Card, View
from .game import Game, PlayerState, RollContext, Side, Team


class NeedDecision(Exception):
    def __init__(self, request: dict):
        super().__init__(request.get("kind"))
        self.request = request


class ReplayMismatch(Exception):
    pass


# ------------------------------------------------------------------ views (plain dicts)
def player_view(ps: PlayerState) -> dict:
    c = ps.card
    return {
        "name": c.name, "team": c.team, "positions": list(c.positions), "cost": c.points,
        "speed": c.speed, "power": c.power, "three_pt": c.three_pt, "shot_line": c.shot_line,
        "keywords": list(c.keywords), "markers": ps.markers, "used": ps.used,
        "chart": [{"lo": r.lo, "hi": r.hi, "pts": r.pts, "ast": r.ast, "reb": r.reb} for r in c.rows],
    }


def card_view(c: Card) -> dict:
    return {"name": c.name, "kind": c.kind, "lane": c.lane, "rarity": c.rarity, "text": c.text,
            "discard_cost": c.discard_cost}


def side_view(game: Game, side: Side, show_hand: bool) -> dict:
    out = {
        "name": side.team.name, "score": side.score, "assists": side.assists,
        "lineup": {pos: player_view(ps) for pos, ps in side.lineup.items()},
        "bench": [player_view(ps) for ps in side.bench],
        "hand_count": len(side.hand), "deck_count": len(side.library),
        "double_team": list(side.double_team) if side.double_team else None,
        "quarter_scores": list(side.quarter_scores),
        "box": {k: v[:] for k, v in side.box.items()},
    }
    if show_hand:
        out["hand"] = [card_view(c) for c in side.hand]
    return out


def snapshot(game: Game, me: int) -> dict:
    you, them = game.sides[me], game.sides[1 - me]
    track = game.rebound_track if me == 0 else -game.rebound_track
    return {
        "quarter": game.quarter, "rebound_track": track,
        "rebound_max": len(game.rules.rebound_track) - 1,
        "you": side_view(game, you, True), "bot": side_view(game, them, False),
        "log": list(game.events),
    }


def roll_view(ctx: RollContext, me_offense: bool) -> dict:
    return {
        "pos": ctx.pos, "stat": ctx.stat, "you_on_offense": me_offense,
        "shooter": ctx.offense_player.card.name, "defender": ctx.defense_player.card.name,
        "off_stat": ctx.off_stat(), "def_stat": ctx.def_stat(),
        "matchup_bonus": ctx.matchup_bonus(), "roll_modifier": ctx.roll_modifier(),
        "card_bonus": ctx.mods.roll_bonus, "markers": ctx.offense_player.markers,
    }


# ------------------------------------------------------------------ the bot
class HumanBot:
    def __init__(self, decisions: list, me: int = 0, hint_bot: Optional[HeuristicBot] = None):
        self.decisions = [tuple(d) for d in decisions]
        self.i = 0
        self.me = me
        self.hint_bot = hint_bot or HeuristicBot()

    def _answer(self, kind: str, game: Game, build) -> Any:
        if self.i < len(self.decisions):
            k, value = self.decisions[self.i]
            if k != kind:
                raise ReplayMismatch(f"decision {self.i}: expected {kind}, recorded {k}")
            self.i += 1
            return value
        request = {"kind": kind, "index": self.i, "state": snapshot(game, self.me)}
        request.update(build())
        raise NeedDecision(request)

    # -- lineups and double teams --------------------------------------
    def choose_lineup(self, game: Game, side: Side, quarter: int) -> dict[str, PlayerCard]:
        def build():
            hint = self.hint_bot.choose_lineup(game, side, quarter)
            return {"quarter": quarter,
                    "players": [player_view(ps) for ps in side.all_players()],
                    "current": {pos: ps.card.name for pos, ps in side.lineup.items()},
                    "hint": {pos: c.name for pos, c in hint.items()}}
        value = self._answer("lineup", game, build)
        by_name = {ps.card.name: ps.card for ps in side.all_players()}
        return {pos: by_name[value[pos]] for pos in POSITIONS}

    def choose_double_team(self, game: Game, side: Side) -> Optional[tuple[str, str]]:
        def build():
            hint = self.hint_bot.choose_double_team(game, side)
            opp = game.other(side)
            options = []
            for helped in POSITIONS:
                for helper in ADJACENT[helped]:
                    options.append({
                        "helped": helped, "helper": helper,
                        "helped_defender": side.lineup[helped].card.name,
                        "helper_defender": side.lineup[helper].card.name,
                        "helped_shooter": opp.lineup[helped].card.name,
                        "helper_shooter": opp.lineup[helper].card.name,
                    })
            return {"options": options, "hint": list(hint) if hint else None,
                    "helped_bonus": game.rules.double_team_helped_bonus,
                    "helper_penalty": game.rules.double_team_helper_penalty}
        value = self._answer("double_team", game, build)
        return tuple(value) if value else None

    # -- turn ----------------------------------------------------------
    def choose_scorer(self, game: Game, side: Side) -> str:
        def build():
            opp = game.other(side)
            unused = [pos for pos, ps in side.lineup.items() if not ps.used]
            previews = {}
            for pos in unused:
                previews[pos] = {s: RollContext(game, side, opp, pos, s).matchup_bonus() for s in ("speed", "power")}
            return {"options": unused, "bonus": previews, "hint": self.hint_bot.choose_scorer(game, side)}
        return self._answer("scorer", game, build)

    def choose_stat(self, game: Game, side: Side, pos: str) -> str:
        def build():
            opp = game.other(side)
            bonus = {s: RollContext(game, side, opp, pos, s).matchup_bonus() for s in ("speed", "power")}
            return {"pos": pos, "shooter": side.lineup[pos].card.name, "defender": opp.lineup[pos].card.name,
                    "bonus": bonus, "hint": self.hint_bot.choose_stat(game, side, pos)}
        return self._answer("stat", game, build)

    def choose_card(self, game: Game, ctx: RollContext, offense: bool) -> Optional[Card]:
        side = ctx.offense if offense else ctx.defense
        kind = "offense" if offense else "defense"
        legal = [c for c in side.hand if c.kind == kind and c.can_play(View(ctx, offense))]
        if not legal:
            return None  # nothing to decide

        def build():
            cards = []
            seen = set()
            for c in side.hand:
                if c.name in seen:
                    continue
                seen.add(c.name)
                gain = self.hint_bot.card_gain(ctx, c, offense) if c.kind == kind else None
                entry = card_view(c)
                entry["playable"] = c in legal
                entry["gain"] = None if gain is None else round(gain, 2)
                cards.append(entry)
            hint = self.hint_bot.choose_card(game, ctx, offense)
            return {"offense": offense, "roll": roll_view(ctx, offense), "cards": cards,
                    "hint": hint.name if hint else None}
        value = self._answer("card", game, build)
        if value is None:
            return None
        for c in legal:
            if c.name == value:
                return c
        raise ReplayMismatch(f"card {value!r} is not playable here")

    def choose_assists(self, game: Game, ctx: RollContext, natural: int) -> int:
        def build():
            base = natural + ctx.roll_modifier()
            card = ctx.offense_player.card
            rows = []
            for k in range(ctx.offense.assists + 1):
                pts, ast, reb = ctx.adjust(card.result(base + k))
                rows.append({"spend": k, "total": base + k, "pts": pts, "ast": ast, "reb": reb})
            return {"natural": natural, "base_total": base, "max": ctx.offense.assists,
                    "roll": roll_view(ctx, True), "rows": rows,
                    "hint": self.hint_bot.choose_assists(game, ctx, natural)}
        return int(self._answer("assists", game, build))

    def choose_discards(self, game: Game, side: Side, n: int, exclude: Optional[Card]) -> list[Card]:
        candidates = [c for c in side.hand if c is not exclude]
        if len(candidates) <= n:
            return candidates

        def build():
            hint = self.hint_bot.choose_discards(game, side, n, exclude)
            return {"n": n, "cards": [card_view(c) for c in candidates], "hint": [c.name for c in hint]}
        names = list(self._answer("discards", game, build))
        out, pool = [], list(candidates)
        for name in names:
            c = next(c for c in pool if c.name == name)
            pool.remove(c)
            out.append(c)
        return out

    def choose_brute_force(self, game: Game, side: Side, max_discard: int, per_card: int) -> int:
        def build():
            return {"max": min(max_discard, len(side.hand)), "per_card": per_card,
                    "hint": self.hint_bot.choose_brute_force(game, side, max_discard, per_card)}
        return int(self._answer("brute_force", game, build))

    def choose_foul_shooter(self, game: Game, side: Side) -> PlayerState:
        def build():
            hint = self.hint_bot.choose_foul_shooter(game, side)
            return {"options": [{"pos": pos, "name": ps.card.name, "shot_line": ps.card.shot_line}
                                for pos, ps in side.lineup.items()],
                    "hint": next(pos for pos, ps in side.lineup.items() if ps is hint)}
        return side.lineup[self._answer("foul_shooter", game, build)]

    def choose_trade(self, game: Game, ctx: RollContext, pts: int, ast: int, reb: int) -> bool:
        def build():
            return {"pts": pts, "ast": ast, "reb": reb,
                    "hint": self.hint_bot.choose_trade(game, ctx, pts, ast, reb)}
        return bool(self._answer("trade", game, build))


# ------------------------------------------------------------------ driver
def run(team_you: Team, team_bot: Team, seed: int, decisions: list) -> dict:
    """Replay a game: you are side 0. Returns {"status": "decision", "request": ...} or
    {"status": "over", ...}."""
    human = HumanBot(decisions, me=0)
    game = Game(team_you, human, team_bot, HeuristicBot(), rng=random.Random(seed), log=True)
    try:
        res = game.play()
    except NeedDecision as need:
        return {"status": "decision", "request": need.request}
    return {"status": "over", "scores": list(res.scores), "overtimes": res.overtimes,
            "quarter_scores": [list(q) for q in res.quarter_scores],
            "state": snapshot(game, 0), "cards_played": [list(c) for c in res.cards_played]}


# ------------------------------------------------------------------ browser bridge (JSON in, JSON out)
_TEAMS: dict = {}


def _team(lane: str, seed: int, name: str) -> Team:
    from .presets import make_team
    key = (lane, int(seed))
    if key not in _TEAMS:
        _TEAMS[key] = make_team(lane, int(seed))
    t = _TEAMS[key]
    return Team(name, t.roster, t.deck)


def team_view(lane: str, seed: int) -> dict:
    t = _team(lane, seed, lane)
    from .presets import NAMES
    return {"lane": lane, "lane_name": NAMES[lane],
            "players": [{"name": p.name, "positions": list(p.positions), "cost": p.points,
                         "speed": p.speed, "power": p.power, "keywords": list(p.keywords)} for p in t.roster],
            "deck": [card_view(c) for c in t.deck]}


def web_lanes() -> str:
    import json
    from .presets import LANE_SET, NAMES
    return json.dumps([{"code": l, "name": NAMES[l]} for l in LANE_SET])


def web_team(lane: str, seed: int) -> str:
    import json
    return json.dumps(team_view(lane, seed))


def web_step(setup_json: str, decisions_json: str) -> str:
    """setup: {you_lane, you_seed, bot_lane, bot_seed, seed}; decisions: [[kind, value], ...]."""
    import json
    s = json.loads(setup_json)
    you = _team(s["you_lane"], s["you_seed"], "You")
    bot = _team(s["bot_lane"], s["bot_seed"], "Bot")
    return json.dumps(run(you, bot, int(s["seed"]), json.loads(decisions_json)))
