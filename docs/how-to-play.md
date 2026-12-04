# How to Play — NBA Showdown Cube (draft rules, v0.1)

A two-coach basketball card game based on Richard Garfield's 2002 NBA Showdown. You draft players and strategy cards, build a team under a salary cap, and play four quarters with a twenty-sided die (d20).

## What's on a player card

| Field | What it does |
|---|---|
| **Cost** | Team-building only. Your roster must fit under the cap |
| **Positions** | PG, SG, SF, PF, C. A player can only play a position printed on his card |
| **Speed / Power** | Compared against the player guarding him. Being better gives a bonus to his roll |
| **Chart** | Rows of roll totals (for example `11-15: 5/1/1`). Each row gives **points / assists / rebounds** |
| **Shot Line** | The number a *shot check* must reach (see below), for example 16 |
| **3PT** | A bonus added to 3-point shot checks only |
| **Keyword** | Some players are **Sniper**, **Bruiser**, **Stopper** or **Microwave**. Keywords do nothing alone; strategy cards refer to them |

## Building your team

- **Roster:** 5–12 players (8 is typical). You must be able to fill all five positions.
- **Salary cap:** the whole roster costs **5000 or less**, and your **5 most expensive** players cost **4000 or less**.
- **Strategy deck:** 25 cards from what you drafted. Copies are allowed if you drafted them.

## The court

- Each coach puts 5 players in the five positions. Your PG is guarded by their PG, your SG by their SG, and so on.
- Each coach has an **Assist Track** (0–10) that banks assists for later.
- The coaches share a **Rebound Track** that starts in the center and moves toward whoever gets rebounds.

## Playing a game

**Setup:** each coach shuffles their deck and draws **7** cards. Roll the d20; high roll goes first in Q1.

**A quarter:** coaches alternate turns until all 10 players on the court have rolled once. Each player rolls exactly once per quarter. On your turn:

1. **Pick an unused player** to shoot. The opposing player at that position defends.
2. **Choose Speed or Power.**
3. **Your bonus** is your chosen stat minus the defender's same stat, if that's positive (being lower is never a penalty).
4. **Cards:** you may play **one offense card** on your player. Then your opponent may play **one defense card** on the defender. Resolve both cards now, including any shot checks or foul shots (see below).
5. **Roll the d20** and add:
   - your bonus,
   - **+4 for each hot marker** and **−4 for each cold marker** on your player,
   - any card bonuses.
6. **Assists:** after seeing the roll, you may spend banked assists from your Assist Track, +1 to the total for each one.
7. **Score:** find the total on the player's chart. Score the points, add the assists to your Assist Track, and move the Rebound Track one space toward you per rebound. Then turn the player sideways (used).

**Natural rolls:** a natural (unmodified) **19 or 20** on a scoring roll gives that player a **hot marker**, and a natural **1 or 2** gives a **cold marker**. A new marker of the opposite kind cancels an existing marker instead of being added.

**End of each quarter:**
- Whoever the Rebound Track is closer to scores **1 point per space** it is from the center (up to 6). Then reset it to the center.
- Assist Tracks do **not** reset.
- Turn all players upright.
- After Q1, Q2 and Q3, each coach draws **3** cards.
- The other coach goes first next quarter.

**Before each quarter:**
- **Substitutions:** you may swap bench players in or move players between positions they can play. A player who goes to the bench **loses all his markers**.
- **Double team (optional):** each coach may declare one. A player helps an **adjacent** teammate (C–PF–SF–SG–PG). The helped defender gets **+2 Speed and +2 Power on defense**, and the helper gets **−4 Speed and −4 Power on defense** for the quarter.

**Winning:** after Q4, the higher score wins. If tied, play overtime quarters with no draws.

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

**When it happens:** card effects, including shot checks and foul shots, resolve right after both coaches have played their cards. That is *before* the normal scoring roll, so their points count at once. Then the player makes his normal scoring roll as usual.

**Edge cases:**
- **No markers from shot checks.** A natural 19–20 or 1–2 on a shot check or foul shot gives no marker. Only a scoring roll does, unless the card says otherwise (for example "Natural 19-20: hot marker").
- **"−N points" and "no points"** on defense cards reduce only the **scoring roll's** chart points, never below 0. They don't affect shot checks or foul shots.
- **A natural 1 is not an automatic miss.** Only the total matters.

**Example:** Isaiah Joe has Shot Line 16 and 3PT +5. You play *Splash* ("3-pt shot check at +5: 3 points"). Joe needs d20 + 5 + 5 ≥ 16, which is any natural 6 or better (a 75% chance), to score 3. Then he makes his normal scoring roll. A foul shot for him also needs d20 + 10 ≥ 16 (natural 6+) for 1 point.

## Strategy cards

- **Offense** cards are played on your shooter; **defense** cards on your defender. One of each per roll, at most.
- "This player" means the player the card is played on. "The opposing player" means the one he is matched against.
- "If …" conditions are checked when the card is played. If a condition isn't met, the card can't be played.
- "Rest of the quarter" effects last until the quarter ends.
- "Discard a card to play" means you discard another card from your hand as a cost.
- "Roll: 15-20 …" means roll a separate d20 for that card's effect.

### Glossary for this set

| Term | Meaning |
|---|---|
| **Franchise player** | Your most expensive player currently on the court (ties count) |
| **Superstar** | A franchise player who costs at least **twice** as much as every teammate on the court |
| **Role player** | A player who costs **at most half** as much as your franchise player |
| **Sniper / Bruiser / Stopper / Microwave** | Player keywords. "Sniper only" means the card must be played on a Sniper. "2+ Snipers on the court" counts your five current players |

### The six lanes (archetypes)

Every strategy card belongs to a lane or is Neutral. Drafting toward one or two lanes helps your cards work together.

| Lane | Plan | Look for |
|---|---|---|
| **Pace & Space** | 3-point shot checks | Snipers |
| **Bully Ball** | Power, rebounds, dunks | Bruisers, Power 15+ |
| **Heliocentric Star** | Build around one superstar | One very expensive player and cheaper teammates |
| **Switch-Everything D** | Shut down the opponent | Stoppers |
| **Heat Check** | Get players hot and ride them | Microwave players |
| **Deep Bench** | Role players and depth | Several role players, a deep bench |

## The draft (cube)

- **8 players:** each opens a 15-card pack (players and strategy cards mixed), takes one card, and passes the rest left. Repeat until the packs are empty. Then pack 2 passes right and pack 3 passes left: 45 picks each.
- **4 players:** same format, using a random half of the cube.
- **After drafting:** build a roster under the cap and a 25-card strategy deck from your picks. Aim for roughly 12–15 players and 30 strategy cards.
