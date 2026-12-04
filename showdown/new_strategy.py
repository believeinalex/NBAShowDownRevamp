"""New-set strategy cards, v4 (tuning pass after playtest round 2 and the lane gauntlet): six lanes plus neutral, with C/U/R rarity.

Lanes (see docs/new-set-strategy.md):
  N  Neutral                - glue any deck can play
  P  Pace & Space           - Sniper keyword, 3 Point shot checks
  B  Bully Ball             - Bruiser keyword, Power, rebounds, 15+ Power dunks
  H  Heliocentric Star      - your franchise player (highest cost on the court), assists
  D  Switch-Everything D    - Stopper keyword, strong defense (the 2002 set's defense was weak)
  M  Heat Check             - hot markers, Microwave keyword
  E  Deep Bench             - role players (cost at most half your franchise player), bench depth

Cube copies by rarity: C x3, U x2, R x1.
Design rules learned from the 2002 analysis:
  * an average card should be worth about 1 point when played in-lane
  * unconditional flat points need a cost or a lane condition
  * every situational card has a fallback or a reliable enabler in its lane
"""
from __future__ import annotations

from .effects import (Adjust, Branch, BruteForce, Card, Cleanse, CoolTeam, DrawDiscard, FoulShots, GainAssists,
                      GiveMarker, If, LoseAssists, QuarterBuff, Rebound, RollBonus, RollBonusFor, Score, ScoreFor,
                      ShotCheck, StatMod, TeamHotMarkers, View, ZeroPoints)
from .original_strategy import all_of, any_of, at_least, is_hot, more

CHEAP = 250  # legacy absolute threshold (unused by cards since v3)
COPIES = {"C": 3, "U": 2, "R": 1}


# ------------------------------------------------------------------ conditions
def kw(word: str, who: str = "this"):
    return lambda v: word in v.player(who).card.keywords


def team_kw_count(word: str):
    return lambda v: sum(word in ps.card.keywords for ps in v.owner.lineup.values())


def team_has(word: str, n: int = 1):
    return lambda v: team_kw_count(word)(v) >= n


def franchise(v: View) -> bool:
    """This player is (tied for) the most expensive player on his team's court."""
    return v.me.card.points >= max(ps.card.points for ps in v.owner.lineup.values())


def opp_franchise(v: View) -> bool:
    return v.opp.card.points >= max(ps.card.points for ps in v.opponent.lineup.values())


def cheap(limit: int = CHEAP, who: str = "this"):
    return lambda v: v.player(who).card.points <= limit


def quarter_at_least(q: int):
    return lambda v: v.game.quarter >= q


def opp_is_hot(v: View) -> bool:
    return v.opp.markers > 0


def is_cold(v: View) -> bool:
    return v.me.markers < 0


def bench_size(v: View) -> int:
    return len(v.owner.bench)


def cheap_on_court(v: View) -> int:
    return sum(ps.card.points <= CHEAP for ps in v.owner.lineup.values())


def franchise_cost(side) -> int:
    return max((ps.card.points for ps in side.lineup.values()), default=0)


def role(who: str = "this"):
    """Role player: costs at most half as much as his team's franchise player (on the court)."""
    def cond(v: View) -> bool:
        side = v.side_of(who)
        return 2 * v.player(who).card.points <= franchise_cost(side)
    return cond


def role_on_court(v: View) -> int:
    top = franchise_cost(v.owner)
    return sum(2 * ps.card.points <= top for ps in v.owner.lineup.values())


def role_count(n: int):
    return lambda v: role_on_court(v) >= n


def role_filter(v: View):
    """QuarterBuff filter, fixed when the card is played."""
    top = franchise_cost(v.owner)
    return lambda ps: 2 * ps.card.points <= top


def hot_markers(v: View) -> int:
    return max(0, v.me.markers)


def is_cheap_player(ps) -> bool:
    return ps.card.points <= CHEAP


def is_alpha(ps, lineup) -> bool:
    """`ps` is the franchise player and costs at least twice any teammate on the court."""
    others = [x.card.points for x in lineup if x is not ps]
    return ps.card.points >= 2 * max(others, default=0)


def alpha(v: View) -> bool:
    """Superstar: this player costs at least twice as much as any teammate on the court."""
    return is_alpha(v.me, list(v.owner.lineup.values()))


def team_alpha(v: View) -> bool:
    """Your court has a superstar, and it isn't this player."""
    lineup = list(v.owner.lineup.values())
    return any(is_alpha(ps, lineup) for ps in lineup if ps is not v.me)


def cheap_count(n: int):
    return lambda v: cheap_on_court(v) >= n


def is_stopper(ps) -> bool:
    return "Stopper" in ps.card.keywords


def C(num, name, kind, lane, rarity, effects, **kw_):
    return Card(num, name, kind, effects, lane=lane, rarity=rarity, **kw_)


O, D = "offense", "defense"


def build() -> list[Card]:
    return [
        # ================================================================ Neutral
        C("N01", "Catch and Shoot", O, "N", "C", [ShotCheck("this", 4, 2)], text="Shot check at +4: 2 points."),
        C("N02", "Extra Pass", O, "N", "C", [Adjust(ast=1), RollBonus(1)], text="+1 to the roll and +1 Assist."),
        C("N03", "Hand in the Face", D, "N", "C", [Adjust(pts=-2)], text="Opposing player gets -2 points."),
        C("N04", "Ball Pressure", D, "N", "C", [StatMod("def", speed=3)], text="+3 Speed on defense."),
        C("N05", "Box Out", D, "N", "C", [StatMod("def", power=2), Rebound(1)],
          text="+2 Power on defense. You get a Rebound."),
        C("N06", "To the Line", O, "N", "C", [FoulShots("this", 2)], keyword="Foul Shot", text="Take 2 foul shots."),
        C("N07", "Scouting Report", D, "N", "U", [StatMod("def", 2, 2), DrawDiscard(1, 0)],
          text="+2 Speed and +2 Power on defense. Draw a card."),
        C("N08", "Transition Bucket", O, "N", "U", [Score("this", 2)], discard_cost=1,
          text="Discard a card to play. This player scores 2 points."),
        C("N09", "Momentum", O, "N", "U", [RollBonus(3)], text="+3 to the scoring roll."),
        C("N10", "Charge Drawn", D, "N", "U", [Adjust(pts=-2), LoseAssists("opposing", 1)], requires=more("speed"),
          text="If this player has more Speed: -2 points and the opposing team loses 1 Assist."),
        C("N11", "Timeout", D, "N", "U", [DrawDiscard(2, 1), StatMod("def", 1, 1)],
          text="Draw 2, discard 1. +1 Speed and +1 Power on defense."),
        C("N12", "Second Wind", O, "N", "U", [Cleanse(), RollBonus(2)],
          text="Remove all cold markers from this player. +2 to the roll."),
        C("N13", "Lockdown", D, "N", "R", [ZeroPoints()], discard_cost=1,
          requires=any_of(more("speed", 2), more("power", 2)),
          text="Discard a card to play. If this player has 2+ more Speed or 2+ more Power: no points."),
        C("N14", "Buzzer Beater", O, "N", "R", [ShotCheck("this", 4, 3, three=True)], keyword="3 Point",
          requires=quarter_at_least(4), text="4th quarter or later. 3-pt shot check at +4: 3 points."),
        C("N15", "Veteran Savvy", O, "N", "R", [Score("this", 1), Adjust(ast=2, reb=1)],
          text="This player scores 1 point and gets +2 Assists and +1 Rebound."),
        C("N16", "Full-Court Press", D, "N", "R", [QuarterBuff("all", deff=1), LoseAssists("opposing", 1)],
          text="Rest of the quarter: your players +1 Speed/Power on defense. Opposing team loses 1 Assist."),

        # ================================================================ Pace & Space
        C("P01", "Corner Three", O, "P", "C", [ShotCheck("this", 0, 3, three=True)], keyword="3 Point",
          text="3-pt shot check: 3 points."),
        C("P02", "Drive and Kick", O, "P", "C", [Adjust(ast=2)], text="+2 Assists on this roll."),
        C("P03", "Pull-Up Three", O, "P", "C", [ShotCheck("this", 2, 3, three=True)], keyword="3 Point",
          requires=more("speed"), text="If more Speed: 3-pt shot check at +2: 3 points."),
        C("P04", "Closeout", D, "P", "C", [StatMod("def", speed=3), If(kw("Sniper", "opposing"), [Adjust(pts=-2)])],
          text="+3 Speed on defense. If the opposing player is a Sniper: -2 points."),
        C("P05", "Splash", O, "P", "U", [ShotCheck("this", 4, 3, three=True)], keyword="3 Point",
          requires=kw("Sniper"), text="Sniper only. 3-pt shot check at +4: 3 points."),
        C("P06", "Five-Out", O, "P", "U", [RollBonus(1), If(team_has("Sniper", 2), [RollBonus(3)])],
          text="+1 to the roll; +4 instead if you have 2+ Snipers on the court."),
        C("P07", "Relocation", O, "P", "U", [ShotCheck("this", 1, 3, three=True, on_make=[GainAssists(1)])],
          keyword="3 Point", text="3-pt shot check at +1: 3 points and +1 Assist."),
        C("P08", "Run Them Off the Line", D, "P", "U", [StatMod("def", speed=2), Adjust(pts=-2)],
          requires=more("speed"), text="If more Speed: +2 Speed on defense and -2 points."),
        C("P09", "Logo Three", O, "P", "R", [ShotCheck("this", -1, 4, three=True, hot_naturals=(18, 19, 20))], requires=kw("Sniper"),
          keyword="3 Point", text="Sniper only. 3-pt shot check at -1: FOUR points. Natural 18-20: hot marker."),
        C("P10", "Splash Brothers", O, "P", "R",
          [ShotCheck("this", 0, 3, three=True), ShotCheck("this", 0, 3, three=True)], keyword="3 Point",
          requires=team_has("Sniper", 2), text="2+ Snipers on the court: two 3-pt shot checks: 3 points each."),
        C("P11", "Gravity", O, "P", "R", [QuarterBuff("others", off=1)], requires=kw("Sniper"),
          text="Sniper only. Rest of the quarter: your other players +1 Speed/Power on offense."),
        C("P12", "Moreyball", O, "P", "R", [ShotCheck("this", 6, 3, three=True), Adjust(ast=1)], keyword="3 Point",
          discard_cost=1, text="Discard a card. 3-pt shot check at +6: 3 points. +1 Assist."),

        # ================================================================ Bully Ball
        C("B01", "Post Up", O, "B", "C", [StatMod("off", power=3)], text="+3 Power on offense."),
        C("B02", "Crash the Glass", O, "B", "C", [Adjust(reb=2)], text="+2 Rebounds on this roll."),
        C("B03", "Wall Up", D, "B", "C", [StatMod("def", power=3), Rebound(1)], text="+3 Power on defense. You get a Rebound."),
        C("B04", "Putback", O, "B", "C", [Score("this", 1), Adjust(reb=1)], requires=more("power"),
          text="If more Power: score 1 point and +1 Rebound."),
        C("B05", "Bully Drive", O, "B", "U", [Score("this", 2)], keyword="Dunk", requires=more("power", 2),
          text="If 2+ more Power: score 2 points."),
        C("B06", "Offensive Board", O, "B", "U", [Adjust(reb=1), If(kw("Bruiser"), [Score("this", 2)])],
          text="+1 Rebound. If this player is a Bruiser, he also scores 2 points."),
        C("B07", "Hard Foul", D, "B", "U", [Adjust(pts=-4), FoulShots("opposing", 1)], requires=more("power"),
          text="If more Power: -4 points; the opposing player takes 1 foul shot."),
        C("B08", "Size Advantage", O, "B", "U", [RollBonus(2), If(at_least("power", 13), [RollBonus(2)])],
          text="+2 to the roll; +4 if this player has Power 13+."),
        C("B09", "Poster Dunk", O, "B", "R", [Score("this", 2), Branch([(1, 12, []), (13, 20, [GiveMarker("opposing", False)])])], keyword="Dunk",
          requires=any_of(at_least("power", 13), kw("Bruiser")),
          text="Bruiser or Power 13+: score 2 points. Roll: 13-20 the opposing player gets a cold marker."),
        C("B10", "Twin Towers", O, "B", "R", [QuarterBuff("all", off=1, deff=1)], requires=team_has("Bruiser", 2),
          text="2+ Bruisers on the court: rest of the quarter, your players +1 Speed/Power on offense and defense."),
        C("B11", "Glass Eater", O, "B", "R", [Rebound(2), Adjust(reb=1)],
          text="Move the rebound marker 2 spaces your way. +1 Rebound."),
        C("B12", "Rim Wrecker", O, "B", "R", [BruteForce(2, 3)], keyword="Dunk", requires=at_least("power", 14),
          text="Power 14+: discard up to 2 other cards; score 3 points per card."),

        # ================================================================ Heliocentric Star
        C("H01", "Isolation", O, "H", "C", [RollBonus(2), If(alpha, [RollBonus(2)])], requires=franchise,
          text="Franchise player only: +2 to the roll; +4 if he is a superstar."),
        C("H02", "Hockey Assist", O, "H", "C", [GainAssists(2)], text="Add 2 to your Assist Track."),
        C("H03", "Screen for the Star", O, "H", "C", [Adjust(ast=1, reb=1)], text="+1 Assist and +1 Rebound."),
        C("H04", "Load Up", D, "H", "C", [StatMod("def", 3, 3)], requires=opp_franchise,
          text="If the opposing player is their franchise player: +3 Speed/Power on defense."),
        C("H05", "Takeover", O, "H", "U", [RollBonus(3), If(alpha, [RollBonus(2)])], requires=all_of(franchise, quarter_at_least(3)),
          text="Franchise player, 3rd quarter or later: +3 to the roll; +5 if he is a superstar."),
        C("H06", "Run It Through Him", O, "H", "U", [Adjust(ast=2), RollBonus(1)], requires=franchise,
          text="Franchise player only: +1 to the roll and +2 Assists."),
        C("H07", "Superstar Whistle", O, "H", "U", [FoulShots("this", 2), If(alpha, [FoulShots("this", 1)])], keyword="Foul Shot", requires=franchise,
          text="Franchise player only: take 2 foul shots; 3 if he is a superstar."),
        C("H08", "Clear Out", O, "H", "U", [Score("this", 2)], requires=all_of(franchise, more("speed")),
          text="Franchise player with more Speed: score 2 points."),
        C("H09", "MVP Mode", O, "H", "R", [RollBonus(3), If(alpha, [Branch([(1, 14, []), (15, 20, [GiveMarker("this", True)])])])],
          requires=franchise,
          text="Franchise player only: +3 to the roll. If he is a superstar, roll: 15-20 hot marker."),
        C("H10", "Heliocentric", O, "H", "R", [GainAssists(3), Adjust(ast=1)],
          text="Add 3 to your Assist Track. +1 Assist."),
        C("H11", "Point God", O, "H", "R", [Score("this", 2), Adjust(ast=3)], requires=any_of(franchise, at_least("speed", 15)),
          text="Franchise player or Speed 15+: score 2 points and +3 Assists."),
        C("H12", "Legacy Game", O, "H", "R", [Score("this", 2), If(alpha, [Score("this", 2)])], requires=all_of(franchise, quarter_at_least(3)),
          text="Franchise player, 3rd quarter or later: score 2 points; 4 if he is a superstar."),

        # ================================================================ Switch-Everything D
        C("D01", "Switch", D, "D", "C", [StatMod("def", 2, 2), If(kw("Stopper"), [StatMod("def", 1, 1)])],
          text="+2 Speed and +2 Power on defense; +3 instead if this player is a Stopper."),
        C("D02", "Strip", D, "D", "C", [LoseAssists("opposing", 1), Adjust(pts=-1)], requires=more("speed"),
          text="If more Speed: -1 point and the opposing team loses 1 Assist."),
        C("D03", "Contest", D, "D", "C", [Adjust(pts=-2)], requires=any_of(more("speed"), more("power"), kw("Stopper")),
          text="If this player is a Stopper or has more Speed or more Power: -2 points."),
        C("D04", "Help Defense", D, "D", "C", [Adjust(pts=-1), If(kw("Stopper"), [Adjust(pts=-1)])],
          text="-1 point; -2 instead if this player is a Stopper."),
        C("D05", "Lockdown Defender", D, "D", "U", [StatMod("def", 2, 2), Adjust(pts=-1)], requires=kw("Stopper"),
          text="Stopper only: +2 Speed/Power on defense and -1 point."),
        C("D06", "Deflection", D, "D", "U", [LoseAssists("opposing", 2), DrawDiscard(1, 0)],
          text="The opposing team loses 2 Assists. Draw a card."),
        C("D07", "Rim Protection", D, "D", "U", [Adjust(pts=-2), Rebound(1)], requires=at_least("power", 13),
          text="Power 13+: -2 points and you get a Rebound."),
        C("D08", "Shot Clock Violation", D, "D", "U", [ZeroPoints()], requires=all_of(more("speed"), more("power")), discard_cost=1,
          text="Discard a card to play. If more Speed AND more Power: the opposing player scores no points on his roll."),
        C("D09", "Defensive Player of the Year", D, "D", "R", [Adjust(pts=-3), Branch([(1, 16, []), (17, 20, [GiveMarker("opposing", False)])])],
          requires=kw("Stopper"), text="Stopper only: -3 points. Roll: 17-20 the opposing player gets a cold marker."),
        C("D10", "Switch Everything", D, "D", "R", [QuarterBuff("all", deff=2)],
          text="Rest of the quarter: your players +2 Speed/Power on defense."),
        C("D11", "Chase-Down Block", D, "D", "R", [Adjust(pts=-2), If(kw("Stopper"), [Adjust(pts=-1), Branch([(1, 17, []), (18, 20, [GiveMarker("this", True)])])])],
          text="-2 points. If this player is a Stopper: -3 instead, and roll: 18-20 he gets a hot marker."),
        C("D12", "Pick Six", O, "D", "R", [Score("this", 2), If(kw("Stopper"), [RollBonus(2)])],
          text="Steal and score: this player scores 2 points; if he is a Stopper, also +2 to the roll."),

        # ================================================================ Heat Check
        C("M01", "Catch Fire", O, "M", "C", [RollBonus(2), Branch([(1, 14, []), (15, 20, [GiveMarker("this", True)])])],
          text="+2 to the roll. Roll: 15-20 this player gets a hot marker."),
        C("M02", "Feeling It", O, "M", "C", [RollBonus(1), If(is_hot, [RollBonus(2)])],
          text="+1 to the roll; +3 if this player is hot."),
        C("M03", "Instant Offense", O, "M", "C", [ShotCheck("this", 3, 2, hot_naturals=(19, 20))],
          text="Shot check at +3: 2 points. Natural 19-20: hot marker."),
        C("M04", "Ice Water", D, "M", "C", [Adjust(pts=-1), If(opp_is_hot, [GiveMarker("opposing", False)])],
          text="-1 point. If the opposing player is hot, he also gets a cold marker."),
        C("M05", "Bombs Away", O, "M", "U",
          [ShotCheck("this", 2, 3, three=True, hot_naturals=(18, 19, 20), cold_naturals=(1, 2, 3))],
          keyword="3 Point", text="3-pt shot check at +2: 3 points. Natural 18-20 hot; 1-3 cold."),
        C("M06", "Can't Miss", O, "M", "U", [Score("this", 1), ScoreFor(hot_markers, 1, 3)],
          text="This player scores 1 point, plus 1 per hot marker on him (max 3)."),
        C("M07", "Microwave", O, "M", "U", [RollBonus(2), Branch([(1, 10, []), (11, 20, [GiveMarker("this", True)])])], requires=kw("Microwave"),
          text="Microwave only: +2 to the roll. Roll: 11-20 this player gets a hot marker."),
        C("M08", "Shake It Off", O, "M", "U", [RollBonus(2), If(is_cold, [Cleanse(), GiveMarker("this", True)])],
          text="+2 to the roll. If this player is cold: remove his cold markers and give him a hot marker."),
        C("M09", "On Fire", O, "M", "R", [RollBonus(3), Branch([(1, 12, []), (13, 20, [GiveMarker("this", True)])])],
          requires=any_of(kw("Microwave"), is_hot),
          text="Microwave or hot players only: +3 to the roll. Roll: 13-20 this player gets a hot marker."),
        C("M10", "Heat Wave", O, "M", "R", [RollBonus(1), Branch([(1, 12, []), (13, 19, [GiveMarker("this", True)]), (20, 20, [TeamHotMarkers()])])],
          text="+1 to the roll. Roll: 13-19 this player gets a hot marker; 20 each of your players does."),
        C("M11", "Flamethrower", O, "M", "R",
          [ShotCheck("this", 2, 3, three=True), ShotCheck("this", 2, 3, three=True)], keyword="3 Point",
          requires=is_hot, text="If hot: two 3-pt shot checks at +2: 3 points each."),
        C("M12", "Kill the Momentum", D, "M", "R", [Adjust(pts=-2), CoolTeam()],
          text="-2 points. Each hot opposing player gets a cold marker."),

        # ================================================================ Deep Bench
        C("E01", "Hustle Play", O, "E", "C", [Score("this", 1), Adjust(reb=1)], requires=role(),
          text="Role player: score 1 point and +1 Rebound."),
        C("E02", "Fresh Legs", O, "E", "C", [RollBonus(3), If(lambda v: v.me.benched_last_quarter, [RollBonus(2)])],
          text="+3 to the roll; +5 if this player was on the bench last quarter."),
        C("E03", "Glue Guy", O, "E", "C", [Adjust(ast=1, reb=1), RollBonus(1)], requires=role(),
          text="Role player: +1 to the roll, +1 Assist, +1 Rebound."),
        C("E04", "Bench Mob", D, "E", "C", [StatMod("def", 2, 2), Adjust(pts=-1), If(role(), [StatMod("def", 1, 1), Adjust(pts=-1)])],
          text="+2 Speed/Power on defense and -1 point; +3 and -2 if this player is a role player."),
        C("E05", "Spark Plug", O, "E", "U", [RollBonus(5)], requires=role(),
          text="Role player: +5 to the roll."),
        C("E06", "Next Man Up", O, "E", "U", [RollBonusFor(bench_size, 1, 4)],
          text="+1 to the roll for each player on your bench (max +4)."),
        C("E07", "Energy Guy", D, "E", "U", [Adjust(pts=-1), Rebound(1), If(role(), [Adjust(pts=-1)])],
          text="-1 point and you get a Rebound; -2 points if this player is a role player."),
        C("E08", "Depth Chart", O, "E", "U", [Score("this", 1), DrawDiscard(1, 0)], requires=role(),
          text="Role player: score 1 point and draw a card."),
        C("E09", "Sixth Man of the Year", O, "E", "R", [Score("this", 1), If(role_count(3), [Score("this", 1), Branch([(1, 15, []), (16, 20, [GiveMarker("this", True)])])])],
          requires=role(), text="Role player: score 1 point. With 3+ role players on your court: score 2 instead, "
                                 "and roll: 16-20 hot marker."),
        C("E10", "Role Players Win Rings", O, "E", "R", [QuarterBuff("all", off=1), QuarterBuff("filter", off=2, only_view=role_filter)],
          text="Rest of the quarter: your players +1 Speed/Power on offense; role players +3 instead."),
        C("E11", "Two-Way Contract", O, "E", "R", [ScoreFor(role_on_court, 1, 3)],
          text="Score 1 point per role player on your court (max 3)."),
        C("E12", "Junkyard Dog", D, "E", "R", [Adjust(pts=-3), Rebound(1)], requires=role(),
          text="Role player: -3 points and you get a Rebound."),
        # ================================================================ v2 additions
        # Pace & Space
        C("P13", "Spot-Up", O, "P", "C", [RollBonus(1), If(kw("Sniper"), [RollBonus(2)])],
          text="+1 to the roll; +3 if this player is a Sniper."),
        C("P14", "Stunt", D, "P", "C", [StatMod("def", speed=2), Adjust(pts=-1)], requires=more("speed"),
          text="If more Speed: +2 Speed on defense and -1 point."),
        C("P15", "Spacing", O, "P", "U", [QuarterBuff("others", off=1)], requires=team_has("Sniper", 2),
          text="2+ Snipers on the court: rest of the quarter, your other players +1 Speed/Power on offense."),
        C("P16", "Swing Swing", O, "P", "U", [GainAssists(1), ShotCheck("this", 0, 3, three=True)], keyword="3 Point",
          requires=team_has("Sniper", 2), text="2+ Snipers on the court: add 1 to your Assist Track; "
                                               "3-pt shot check: 3 points."),
        C("P17", "Bang!", O, "P", "R", [ShotCheck("this", 2, 3, three=True, on_make=[GainAssists(2)])],
          keyword="3 Point", requires=kw("Sniper"),
          text="Sniper only. 3-pt shot check at +2: 3 points, and add 2 to your Assist Track."),
        # Bully Ball
        C("B13", "Drop Step", O, "B", "C", [RollBonus(3)], requires=more("power"), text="If more Power: +3 to the roll."),
        C("B14", "Body Up", D, "B", "C", [StatMod("def", power=2), If(kw("Bruiser"), [Adjust(pts=-1)])],
          text="+2 Power on defense; also -1 point if this player is a Bruiser."),
        C("B15", "And-One", O, "B", "U", [Score("this", 1), FoulShots("this", 1)], requires=kw("Bruiser"),
          text="Bruiser only: score 1 point and take 1 foul shot."),
        C("B16", "Rebound Battle", D, "B", "U", [Rebound(1), If(kw("Bruiser"), [Rebound(1)])],
          text="You get a Rebound; 2 if this player is a Bruiser."),
        C("B17", "Bash Brothers", O, "B", "R", [Rebound(2), Score("this", 1)], requires=team_has("Bruiser", 2),
          text="2+ Bruisers on the court: you get 2 Rebounds and this player scores 1 point."),
        # Heliocentric Star
        C("H13", "Open Look", O, "H", "C", [RollBonus(2), If(team_alpha, [RollBonus(1)])], requires=lambda v: not franchise(v),
          text="Not your franchise player: +2 to the roll; +3 if a teammate on the court is a superstar."),
        C("H14", "Double the Star", D, "H", "C", [Adjust(pts=-2)], requires=opp_franchise,
          text="If the opposing player is their franchise player: -2 points."),
        C("H15", "Star Treatment", O, "H", "U", [FoulShots("this", 1), Adjust(ast=1), If(team_alpha, [FoulShots("this", 1)])],
          keyword="Foul Shot", requires=lambda v: not franchise(v),
          text="Not your franchise player: take 1 foul shot and +1 Assist; 2 foul shots if a teammate on the court is a superstar."),
        C("H16", "Draw and Dish", O, "H", "U", [GainAssists(2), Adjust(ast=1)], requires=franchise,
          text="Franchise player only: add 2 to your Assist Track and +1 Assist."),
        C("H17", "The Closer", O, "H", "R", [RollBonus(3), If(alpha, [Score("this", 2)])], requires=all_of(franchise, quarter_at_least(3)),
          text="Franchise player, 3rd quarter or later: +3 to the roll. If he is a superstar, he also scores 2 points."),
        # Switch-Everything D
        C("D13", "Stay Home", D, "D", "C", [StatMod("def", 2, 2), If(kw("Stopper"), [Adjust(pts=-1)])],
          text="+2 Speed/Power on defense; also -1 point if this player is a Stopper."),
        C("D14", "Passing Lanes", D, "D", "C", [LoseAssists("opposing", 1), StatMod("def", speed=2)],
          text="+2 Speed on defense. The opposing team loses 1 Assist."),
        C("D15", "Shut Down", D, "D", "U", [Adjust(pts=-2), LoseAssists("opposing", 1)], requires=kw("Stopper"),
          text="Stopper only: -2 points and the opposing team loses 1 Assist."),
        C("D16", "Stops to Starts", O, "D", "U", [RollBonus(2), If(kw("Stopper"), [RollBonus(1), Adjust(ast=1)])],
          text="+2 to the roll; if this player is a Stopper, +3 and +1 Assist."),
        C("D17", "No Easy Buckets", D, "D", "R", [QuarterBuff("filter", deff=2, only=is_stopper), Adjust(pts=-1)],
          requires=team_has("Stopper", 2),
          text="2+ Stoppers on the court: -1 point. Rest of the quarter, your Stoppers +2 Speed/Power on defense."),
        # Heat Check
        C("M13", "Hot Streak", O, "M", "C", [RollBonus(1), If(is_hot, [Score("this", 2)])],
          text="+1 to the roll. If this player is hot, he also scores 2 points."),
        C("M14", "Rhythm", O, "M", "C", [RollBonus(2), Branch([(1, 16, []), (17, 20, [GiveMarker("this", True)])])],
          text="+2 to the roll. Roll: 17-20 this player gets a hot marker."),
        C("M15", "Instant Heat", O, "M", "U", [ShotCheck("this", 3, 2, hot_naturals=(17, 18, 19, 20))],
          text="Shot check at +3: 2 points. Natural 17-20: hot marker."),
        C("M16", "Cool Down", D, "M", "U", [StatMod("def", 3, 3), Adjust(pts=-2)], requires=any_of(opp_is_hot, opp_franchise),
          text="If the opposing player is hot or is their franchise player: +3 Speed/Power on defense and -2 points."),
        C("M17", "Unconscious", O, "M", "R", [ShotCheck("this", 4, 2), ShotCheck("this", 4, 2)],
          requires=is_hot, text="If hot: two shot checks at +4: 2 points each."),
        # Deep Bench
        C("E13", "Loose Ball", O, "E", "C", [Rebound(1), RollBonus(2)], requires=role(),
          text="Role player: you get a Rebound and +2 to the roll."),
        C("E14", "Rotation", D, "E", "C", [Adjust(pts=-1), DrawDiscard(1, 0)],
          text="-1 point and draw a card."),
        C("E15", "Waiver Wire", O, "E", "U", [DrawDiscard(2, 1), If(role(), [RollBonus(2)])],
          text="Draw 2 cards, then discard 1. +2 to the roll if this player is a role player."),
        C("E16", "Second Unit", O, "E", "U", [RollBonus(2), If(role(), [RollBonus(2), Adjust(ast=1)])],
          text="+2 to the roll; +4 and +1 Assist if this player is a role player."),
        C("E17", "Deep Rotation", D, "E", "R", [QuarterBuff("all", deff=1), QuarterBuff("filter", deff=2, only_view=role_filter)],
          text="Rest of the quarter: your players +1 Speed/Power on defense; role players +3 instead."),
    ]


NEW_CARDS = build()
BY_NAME = {c.name: c for c in NEW_CARDS}
LANES = {"N": "Neutral", "P": "Pace & Space", "B": "Bully Ball", "H": "Heliocentric Star",
         "D": "Switch-Everything D", "M": "Heat Check", "E": "Deep Bench"}


def cube_list() -> list[Card]:
    """Every strategy card in the cube, with copies by rarity."""
    out = []
    for c in NEW_CARDS:
        out.extend([c] * COPIES[c.rarity])
    return out
