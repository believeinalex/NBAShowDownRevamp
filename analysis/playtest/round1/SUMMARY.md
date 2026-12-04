# Playtest Round 1 — Summary

Four AI playtesters started with no knowledge of the game. Each read only `docs/how-to-play.md`, a card list, and sealed pools or draft snapshots. They rolled real dice, coached both sides, and wrote the reports in this folder.

| Tester | Played | Result |
|---|---|---|
| MTG cube drafter (casual NBA fan) | 6 draft snapshots, a sealed build, 2 quarters | 53–65 at half |
| NBA superfan (casual gamer) | Full game | 86–99 |
| Rules lawyer / teacher | Full game, 21 rulings logged | 114–105 |
| Competitive breaker | Full game plus 2,000 games in its own engine | 140–107 |

## Agreed by 3–4 testers

### 1. The rules sheet has gaps (all 4)
- **Shot checks:** does a shot check replace the scoring roll or come on top of it? This is the biggest question. All four played it as an extra roll, which is also what our engine does, and the sheet must say so. Also unclear: do checks give markers, and can assists be spent on them?
- **"-N points":** does it cut card points and shot checks? Is the minimum 0?
- **Track caps:** the Rebound Track (±6?) and Assist Track (10, overflow lost?).
- **Marker timing:** do markers gained this turn affect this roll?
- **Turn order:** a printed, numbered turn order is needed.
- **Defense-card perspective:** "this player" means your defender, and "opposing player" means the shooter.
- **Deck and roster:** is the deck exactly 25 cards? "Roster 5–12" contradicts "aim for 12–15". State that the top-5 cap includes the bench.
- **Who goes first:** who sets lineups first, and who goes first in overtime.
- **Jargon:** cube, sealed and lane need explaining for non-MTG players.
- **Duplicate wording:** "+N Assists" and "Add N to your Assist Track" should be one term.

### 2. Defense can't answer big matchups (all 4)
- The Speed/Power bonus has no cap. Luka is +5 to +8 every roll, and Wemby vs a weak C was +9.
- The double team is never worth declaring: the helper's −4/−4 costs more than the +2/+2 gains.
- Choosing Speed or Power isn't a real decision; you always take the bigger gap.

### 3. Luck swings too much (all 4)
- Hot and cold markers are 10% each way per roll, they stack, and they last all game.
- Benching a cold player clears the marker for free.
- The Rebound Track (1 point per space, up to 6 a quarter) decides games. The breaker measured +12.6 points a game for twin bigs. **Note:** these Rebound Track values are *our assumption*; the real 2002 playmat values are unknown.

### 4. The lanes don't hold together yet (2–3 testers, and our sim agrees)
- **Switch-Everything D has 35 defense cards and 0 offense** (verified). It works like a support color every deck needs, not a lane. Heliocentric and Heat Check have only 6 defense cards each.
- **Heliocentric and Deep Bench merge.** A superstar's teammates are all role players by definition, so one star plus a cheap cast turns on both lanes.
- **Heat Check:** its hot-only cards are dead most of the game. This matches the draft sim (Heat Check 46.9% win rate).

### 5. Card outliers (2+ testers)
- **Too strong:**
  - Next Man Up: +4 for free, since cheap players fill a 12-man roster.
  - Flat "-N points" defense: Contest, Hand in the Face, Hard Foul, Junkyard Dog.
  - Double shot checks: Splash Brothers, Flamethrower, Unconscious.
  - Assist-bank cards: Heliocentric, Hockey Assist, Veteran Savvy, Point God.
  - Rebound cards: Crash the Glass, Glass Eater, Bash Brothers.
  - Free draw: Deflection, Scouting Report.
  - Rim Wrecker.
- **Trap or dead:**
  - Hot-only cards: Feeling It, Hot Streak, Can't Miss, Flamethrower, Unconscious, Ice Water.
  - Kill the Momentum, Transition Bucket, Moreyball, Catch and Shoot, Buzzer Beater.
  - Poster Dunk and Size Advantage's top mode: only 4 players have Power 15+.
  - No Easy Buckets and Weak-Side Help: need 2 Stoppers on court.

### 6. Player pool and prices
- **The cube was missing marquee stars.** Brunson, KD, Booker, Jaylen Brown, Embiid, Sengun, Mobley, Chet, Trae, Sabonis, LaMelo, Fox, JJJ and Jalen Williams are all in the priced pool, but `scripts/curate_cube.py` left them out. It spread non-keyword picks evenly by cost and over-picked 10-cost filler. **This is a curation bug to fix.**
- **Overcosted:** Stoppers (Dunn, White, Ausar, McDaniels, Anunoby), LeBron.
- **Undercosted:** Siakam, Barrett, Davis, Banchero, Raynaud, Zubac, and KAT (a Power 15 Bruiser at 1010).
- **Fan gripes:**
  - Prices: SGA < Cade, Curry < Murray, Jokic < Wemby.
  - Keywords: Wemby and Kawhi aren't Stoppers; Zion is Microwave rather than a Bruiser; KAT isn't a Sniper (+2 3PT).
  - Low stats: Dort has Power 2; Aaron Gordon is Spd 3 / Pow 7.
- **Cheap Sniper/Stopper keyword players** (Hauser, Joe, Dort, Smart) switch on "2+ keyword" cards almost for free.

### 7. Card names (superfan)
- **Pick Six** is a football term.
- **Ice Water** has the clutch meaning backwards: the phrase praises a clutch shooter.
- **Logo Three** scores 4 points.
- **Corner Three** is the weakest three-point card, though it's the easiest shot.
- **Two-Way Contract** doesn't fit its effect.
- **Switch** and **Switch Everything** are easy to confuse.

## What worked
- **Assist spending:** banking assists, then spending them after seeing the roll to reach a chart cliff, is everyone's favorite decision.
- **The salary cap:** the two-tier cap works like a mana curve. Benching Wembanyama so Luka counts as a superstar is a real decision.
- **Bully Ball:** its "if more Power" cards are the cleanest design.
- **Pacing:** about 30 points per quarter, and final scores look like real box scores.
- **Flavor hits:** Superstar Whistle, Takeover, The Closer, Charge Drawn, Hard Foul, Gravity.
- **Fun:** the superfan would play again.
- **Time:** about 75–100 minutes for a first game, 45–60 once players know the turn order. Teaching takes about 20–25 minutes plus 10 for the draft.

## Proposed changes
**Rules (needs a call from the designer, since the brief says "2002 rules, minimal changes"):**
1. Cap the matchup bonus at +5 (or Stoppers reduce it).
2. Rework the double team.
3. Clear markers at the end of each quarter.
4. Rebound Track: max 3 per quarter.
5. Spend at most 3 assists per roll.

**Rules sheet (no gameplay change):**
1. Add the turn order, all clarifications, a worked example turn and a glossary.
2. Write a one-page quick reference following the rules lawyer's list.

**Cards:**
1. Give Switch-D an offensive half, and give every lane about 8 defense cards.
2. Separate Deep Bench from Heliocentric with a bench-based role definition.
3. Give hot-only cards a fallback effect.
4. Nerf the "too strong" list above.
5. Rename the problem cards.

**Players:**
1. Re-curate the cube to include the stars.
2. Revisit the pricing outliers.
3. Fix the keyword gripes where the data supports it.
