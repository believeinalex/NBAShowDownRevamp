# How to Play — NBA Showdown Cube (draft rules, v0.3)

A two-coach basketball card game based on Richard Garfield's 2002 NBA Showdown. You draft players and strategy cards, build a team under a salary cap, and play four quarters with a twenty-sided die (d20).

## New to cube drafting?

- **Cube:** a fixed collection of cards (here, 116 players and 244 strategy cards) that the group drafts from. Nobody owns cards in advance.
- **Pack:** a stack of 15 cards dealt face down. You take one card and pass the rest to your neighbor; then you take one from the pack you're handed, and so on.
- **Lane:** a strategy that certain cards reward (like a "color" in Magic). Drafting one or two lanes makes your cards work together.
- **Sealed:** instead of drafting, you open 3 packs and build from those 45 cards. Good for practice or for two players.

## What's on a player card

| Field | What it does |
|---|---|
| **Cost** | Team-building only. Your roster must fit under the cap |
| **Positions** | PG, SG, SF, PF, C. A player can only play a position printed on his card |
| **Speed / Power** | Compared against the player guarding him. Being better gives a bonus to his roll |
| **Chart** | Rows of roll totals (for example `11-15: 5/1/1`). Each row gives **points / assists / rebounds**. The top row is open-ended (for example `22+`), and any total below 1 counts as 1 |
| **Shot Line** | The number a *shot check* must reach (see below), for example 16 |
| **3PT** | A bonus added to 3-point shot checks only |
| **Keyword** | Some players are **Sniper**, **Bruiser**, **Stopper** or **Microwave**. Keywords do nothing alone; strategy cards refer to them |

## Building your team

- **Draft** about 12–15 players and about 30 strategy cards.
- **Roster:** keep 5–12 of your drafted players (8–10 is typical). You must be able to fill all five positions.
- **Salary cap:** the whole roster costs **5000 or less**, and the **5 most expensive players on the roster** cost **4000 or less**. That counts bench players too: you can't park an expensive player on the bench to dodge the 4000 limit.
  - *Example:* Luka (1590) + Wembanyama (1570) = 3160, so your next three most expensive players can total at most 840.
- **Strategy deck:** exactly **25 cards** from your picks. You may include as many copies as you drafted. If you drafted fewer than 25, play all of them.

## The court and the tracks

- Each coach puts 5 players in the five positions. Your PG is guarded by their PG, your SG by their SG, and so on.
- **Assist Track** (one per coach): starts at 0 and has **no maximum**. Keep count with a die or tokens if you run off the printed track.
  - The track can't go below 0.
  - It never resets during the game.
- **Rebound Track** (shared): starts in the center and runs **8 spaces toward each coach**.
  - Each rebound moves it one space toward the coach who got it.
  - The marker stops at the last space.

## Setup

1. Each coach shuffles their 25-card deck and draws **7**. There are no mulligans and no hand limit.
2. Roll the d20. The high roll goes **first** in Q1.
3. **Place lineups:** the first coach places one player, then the other coach places one, alternating until both have 5 on the court.

## Before each quarter (from Q2 on)

1. **Substitutions.** Both coaches may change their lineups: swap bench players in, or move players to other positions they can play. This quarter's first coach places first, alternating one player at a time.
   - A player who goes to the **bench loses all his markers**.
   - A player who only changes position keeps his markers.
2. **Double team** (optional, one per coach per quarter, **from Q2 on**; there are no double teams in Q1). This quarter's first coach declares first.
   - One of your players **helps** an **adjacent** teammate on **defense**. Adjacency runs C–PF–SF–SG–PG, so PG and C are not adjacent.
   - For the whole quarter, the helped defender gets **+2 Speed and +2 Power on defense**.
   - The helper gets **−4 Speed and −4 Power on defense** when guarding his own man (never below 1).
   - Double teams never affect offense.

## A turn

Coaches alternate turns, starting with this quarter's first coach, until all 10 players on the court have rolled once. On your turn:

1. **Pick a shooter:** any of your players who hasn't rolled this quarter. The opposing player at his position defends.
2. **Choose Speed or Power.** You can't change it later in the turn.
3. **Offense card (optional):** you may play **one offense card** on your shooter.
4. **Defense card (optional):** your opponent may then play **one defense card** on the defender, whether or not you played a card.
5. **Resolve the cards,** offense card first. This includes shot checks, foul shots, card dice rolls ("Roll: 15-20 …") and points scored by cards. Markers that cards give now count for this turn's scoring roll.
6. **Scoring roll.** Roll the d20 and add:
   - your **matchup bonus**: your chosen stat minus the defender's same stat, if positive. Use current numbers, including bonuses from cards and double teams. Being lower is never a penalty.
   - **+4 for each hot marker** and **−4 for each cold marker** on your shooter.
   - any card bonuses ("+3 to the roll").
7. **Spend assists (optional).** After seeing the roll, you may spend assists already on your Assist Track, +1 to the total each. You can't spend assists this roll is about to earn.
8. **Score it.** Find the total on the chart and apply any card changes to that row (for example "+1 Assist", "−2 points"; nothing goes below 0).
   - Add the **points** to your score.
   - Add the **assists** to your Assist Track.
   - Move the **Rebound Track** one space toward you per rebound.
9. **Markers, then done.** If the **natural** die face (before any modifiers or assists) was **19 or 20**, the shooter gets a **hot marker**; if it was **1 or 2**, a **cold marker**. Turn the player sideways: he has rolled this quarter.

## Hot and cold markers

- Each hot marker is **+4** and each cold marker is **−4** on that player's scoring rolls and shot checks.
- Markers of the same kind **stack** with no limit.
- A new marker of the opposite kind **cancels one** existing marker instead of being added.
- Markers come from a scoring roll's natural 19–20 or 1–2, or from cards. Shot checks, foul shots and card dice don't give markers unless the card says so.
- Going to the bench removes all of a player's markers.

## Shot checks and foul shots

A **shot check is a bonus shot on top of the normal roll.** It never replaces the player's scoring roll on the chart.

**To make a shot check** ("shot check at +X: N points"):
1. Roll the d20.
2. Add X.
3. Add **+4 per hot marker** and **−4 per cold marker** on the shooter.
4. On a **3-pt** shot check only, add the player's **3PT** bonus.
5. If the total is **at least the player's Shot Line**, he scores N points.

Speed, Power, the defender and banked assists do **not** apply.

**Foul shot:** a shot check at **+10**, worth 1 point. "Take 2 foul shots" means two separate rolls.

**When it happens:** card effects, including shot checks and foul shots, resolve right after both coaches have played their cards (step 5). That is *before* the normal scoring roll, so their points count at once. Then the player makes his normal scoring roll as usual.

**Edge cases:**
- **No markers from shot checks.** A natural 19–20 or 1–2 on a shot check or foul shot gives no marker. Only a scoring roll does, unless the card says otherwise (for example "Natural 19-20: hot marker").
- **"−N points" and "no points"** on defense cards reduce only the **scoring roll's** chart points, never below 0. They don't affect shot checks, foul shots or points that cards score.
- **A natural 1 is not an automatic miss.** Only the total matters.

**Example:** Isaiah Joe has Shot Line 16 and 3PT +5. You play *Splash* ("3-pt shot check at +5: 3 points"). Joe needs d20 + 5 + 5 ≥ 16, which is any natural 6 or better (a 75% chance), to score 3. Then he makes his normal scoring roll. A foul shot for him also needs d20 + 10 ≥ 16 (natural 6+) for 1 point.

## End of each quarter

1. **Rebounds:** whoever the Rebound Track is closer to scores **1 point per space** it is from the center (up to 8). Then reset it to the center.
2. **Players:** turn all players upright. Assist Tracks do **not** reset.
3. **Draws:** after Q1, Q2 and Q3, each coach draws **3** cards. If your deck is empty, you simply don't draw.
4. **Next quarter:** the other coach goes first.

## Winning and overtime

- After Q4, the higher score wins.
- If tied, play a full **overtime quarter** with the same procedure (substitutions, double teams, 10 rolls, rebound scoring) but **no card draws**. First turn keeps alternating.
- Repeat until someone leads after an overtime quarter.

## Strategy cards

**Card type and timing:**
- **Offense** cards are played on your turn, on your shooter. **Defense** cards are played on your opponent's turn, on your defender.
- The type says *when* you play a card, not what it affects. For example, an offense card can give your team a defensive bonus for the rest of the quarter.
- At most one offense card and one defense card per turn.

**Who is who:**
- **"This player"** is the player the card is played on: your shooter on an offense card, your defender on a defense card.
- **"The opposing player"** is the player he is matched against. On a defense card, that's the shooter.
- **"Teammate"** means another player on your court, never the player himself.
- **"On your court"** means your 5 current players, counting this player.

**Conditions** ("If more Speed", "Power 13+", "Sniper only", "If hot"):
- They are checked **when you play the card**, using current numbers, including bonuses already in effect.
- If a condition isn't met, you can't play the card, and it stays in your hand.
- Once played, a card resolves fully even if its condition stops being true later in the turn.
- "More Speed" / "more Power" compares that stat even if the shooter chose the other one for the roll.
- "More" means strictly more: a tie doesn't count.

**Effects:**

| Wording | Meaning |
|---|---|
| "Score N points" | Points added straight to your score, on top of the chart result |
| "+N Assists" / "+N Rebounds" / "−N points" | Change **this scoring roll's** chart result (nothing goes below 0). The assists then go to your Assist Track and the rebounds move the Rebound Track as usual |
| "Add N to your Assist Track" | Goes straight onto your Assist Track |
| "You get a Rebound" | Moves the Rebound Track one space toward you, the card's owner |
| "+N to the roll" | Adds to this scoring roll's total |
| "+N Speed/Power on defense" | Adds N to **both** Speed and Power while defending |
| "Rest of the quarter" | Lasts until the quarter ends, applies to this turn's roll too, and stacks with other effects |
| "Roll: 15-20 …" | Roll a separate d20 for the card, with no modifiers. It never counts as a natural for markers |
| "Natural 19-20 …" (on a shot check) | Looks at that shot check's die face |
| "Discard a card to play" | A cost: discard a different card from your hand. If you can't, you can't play it |
| "Draw a card" | Draw from your deck (nothing happens if it's empty) |

### Glossary for this set

| Term | Meaning |
|---|---|
| **Franchise player** | The most expensive player on that team's court right now. If two or more tie, they all count |
| **Superstar** | A franchise player who costs at least **twice** as much as every teammate on the court |
| **Role player** | A player who costs **at most half** as much as his own team's franchise player. On a defense card, measure your defender against *your* franchise player |
| **Sniper / Bruiser / Stopper / Microwave** | Player keywords. "Sniper only" means the card must be played on a Sniper. "2+ Snipers on the court" counts your five current players |

These all depend on who is on the court, so they can change after substitutions.

### The six lanes (archetypes)

Every strategy card belongs to a lane or is Neutral.

| Lane | Plan | Look for |
|---|---|---|
| **Pace & Space** | 3-point shot checks | Snipers |
| **Bully Ball** | Power, rebounds, dunks | Bruisers, Power 13+ |
| **Heliocentric Star** | Build around one superstar | One very expensive player and cheaper teammates |
| **Switch-Everything D** | Shut down the opponent | Stoppers |
| **Heat Check** | Get players hot and ride them | Microwave players |
| **Deep Bench** | Role players and depth | Several role players, a deep bench |

## The draft

- **8 players:** each opens a 15-card pack (players and strategy cards mixed), takes one card, and passes the rest **left**. Keep going until the packs are empty. Pack 2 passes **right**, pack 3 passes **left**: 45 picks each.
- **4 players:** same format, using a random half of the cube.
- **2 players:** use sealed (3 packs each) until a two-player draft format is written.
- **After drafting:** build a roster and a 25-card deck from your picks (see *Building your team*).
