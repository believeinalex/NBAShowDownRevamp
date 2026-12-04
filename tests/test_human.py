"""The replay HumanBot: fed a bot's own decisions, it reproduces the bot's game exactly."""
import random

import pytest

from showdown.bots import HeuristicBot
from showdown.effects import View
from showdown.game import Game
from showdown.human import HumanBot, NeedDecision, run
from showdown.presets import make_team


class RecordingBot(HeuristicBot):
    """HeuristicBot that records its answers in HumanBot's decision format."""

    def __init__(self):
        super().__init__()
        self.log = []

    def choose_lineup(self, game, side, quarter):
        v = super().choose_lineup(game, side, quarter)
        self.log.append(("lineup", {pos: c.name for pos, c in v.items()}))
        return v

    def choose_double_team(self, game, side):
        v = super().choose_double_team(game, side)
        self.log.append(("double_team", list(v) if v else None))
        return v

    def choose_scorer(self, game, side):
        v = super().choose_scorer(game, side)
        self.log.append(("scorer", v))
        return v

    def choose_stat(self, game, side, pos):
        v = super().choose_stat(game, side, pos)
        self.log.append(("stat", v))
        return v

    def choose_card(self, game, ctx, offense):
        side = ctx.offense if offense else ctx.defense
        kind = "offense" if offense else "defense"
        legal = [c for c in side.hand if c.kind == kind and c.can_play(View(ctx, offense))]
        v = super().choose_card(game, ctx, offense)
        if legal:
            self.log.append(("card", v.name if v else None))
        return v

    def choose_assists(self, game, ctx, natural):
        v = super().choose_assists(game, ctx, natural)
        self.log.append(("assists", v))
        return v

    def choose_discards(self, game, side, n, exclude):
        v = super().choose_discards(game, side, n, exclude)
        if len([c for c in side.hand if c is not exclude]) > n:
            self.log.append(("discards", [c.name for c in v]))
        return v

    def choose_brute_force(self, game, side, max_discard, per_card):
        v = super().choose_brute_force(game, side, max_discard, per_card)
        self.log.append(("brute_force", v))
        return v

    def choose_foul_shooter(self, game, side):
        v = super().choose_foul_shooter(game, side)
        self.log.append(("foul_shooter", next(p for p, ps in side.lineup.items() if ps is v)))
        return v

    def choose_trade(self, game, ctx, pts, ast, reb):
        v = super().choose_trade(game, ctx, pts, ast, reb)
        self.log.append(("trade", v))
        return v


@pytest.mark.parametrize("lanes,seed", [(("P", "B"), 1), (("H", "D"), 2), (("M", "E"), 3), (("G", "B"), 4)])
def test_replay_reproduces_bot_game(lanes, seed):
    a, b = make_team(lanes[0], seed), make_team(lanes[1], seed + 100)
    rec = RecordingBot()
    ref = Game(a, rec, b, HeuristicBot(), rng=random.Random(seed)).play()
    assert rec.log
    replay = Game(a, HumanBot(rec.log), b, HeuristicBot(), rng=random.Random(seed)).play()
    assert replay.scores == ref.scores
    assert replay.cards_played == ref.cards_played
    assert replay.quarter_scores == ref.quarter_scores


def test_run_asks_then_finishes():
    a, b = make_team("P", 5), make_team("D", 6)
    out = run(a, b, 7, [])
    assert out["status"] == "decision"
    assert out["request"]["kind"] == "lineup"
    assert set(out["request"]["hint"]) == {"PG", "SG", "SF", "PF", "C"}
    # answer every request with the hint: the game must finish
    decisions = []
    for _ in range(1000):
        out = run(a, b, 7, decisions)
        if out["status"] == "over":
            break
        req = out["request"]
        decisions.append((req["kind"], req["hint"]))
    assert out["status"] == "over"
    assert len(out["quarter_scores"][0]) >= 4


def test_need_decision_is_json_friendly():
    import json
    a, b = make_team("H", 8), make_team("M", 9)
    decisions = []
    for _ in range(40):
        out = run(a, b, 3, decisions)
        json.dumps(out)
        if out["status"] == "over":
            break
        decisions.append((out["request"]["kind"], out["request"]["hint"]))
