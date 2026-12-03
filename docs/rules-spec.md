# NBA Showdown (2002) — Rules Spec for the Engine

This is a structured paraphrase of the original 2002 Wizards of the Coast rules (game design: Richard Garfield), written as a spec the simulator can implement. It is not a copy of the rulebook text. Items marked **UNKNOWN** need data from the playmat or the cards.

> Correction to the brief: NBA Showdown had **one set, released in 2002** (228 players: 175 common and 53 rare; 50 strategy cards S1–S50). There was no '04-05 edition, so "2002 rules" is the baseline.

## Components
- d20
- Playmat with five positions per side (PG, SG, SF, PF, C), a Scoring Track per coach, an Assist Track per coach, and a shared Rebound Track
- Hot and cold markers

## Player card
| Field | Notes |
|---|---|
| Speed | Integer. Quickness, steals, outside shots, drives |
| Power | Integer. Inside play and strength |
| Positions | One or more of PG, SG, SF, PF, C |
| Point Value | Team-building cost only; has no effect in play |
| Scoring chart | Rows keyed by roll-total ranges (for example `10-15`, `16-20`), each with PTS, AST and REB for the quarter |
| Shot Line | A marker between two chart rows. A shot check succeeds if the total is at least the lower bound of the row below the line (for example 16+) |
| 3PT Bonus | Some players only. Added to three-point shot checks |
| Rarity | Common or rare |

Known chart-row examples from the rules: `10-15 / 16-20` (McGrady's Shot Line is between them, so a shot check needs 16+) and `12-17 / 18-23`. **UNKNOWN:** typical number of rows, Speed/Power ranges, and PTS/AST/REB values.

## Team building (constructed)
- At least one player for every position. No duplicate players. At most 12 players (8 is typical).
- Total Point Value ≤ **5000**, and the 5 most expensive players ≤ **4000** combined.
- Strategy deck: **40 cards**, at most **4 copies** of each.

## Game structure
1. **Setup:** each coach places 5 players in legal positions (alternating placement, see Substitutions), puts each track at its start, and draws **7** strategy cards. Roll high to go first.
2. **Before each quarter:** substitutions, then double-team declarations (the coach who goes first that quarter declares first).
3. **Each quarter:** coaches alternate turns, starting with this quarter's first player. On each turn the active coach:
   1. Chooses one of their unused (upright) players. The **defender** is the opposing player at the same position.
   2. Chooses **Speed or Power** for the roll.
   3. May play **1 offensive** strategy card on that player.
   4. The opponent may then play **1 defensive** strategy card on the defender, whether or not an offensive card was played.
   5. Rolls d20, then adds:
      - **+max(0, own stat − defender stat)** for the chosen stat. There is no penalty for being lower.
      - **+4 per hot marker** and **−4 per cold marker**.
      - Card bonuses.
      - Optionally, any number of banked **assists** (1 per point, spent from the Assist Track). These are added after seeing the roll.
   6. Looks up the total on the scoring chart, adds PTS to the score and assists to the Assist Track, and moves the Rebound Track one space toward the coach per REB.
   7. Turns the player sideways (used).
4. The quarter ends when all 10 players have rolled.
5. **End of quarter:** the coach the Rebound Track marker sits nearest scores the points shown on that space, then the Rebound Track resets to center. Scoring Tracks reset (scores are written down). Assist Tracks do **not** reset. Players turn upright. Each coach draws **3** cards, except after Q4 and overtime periods.
6. The quarter after, the other coach goes first.
7. After **Q4**, the highest total wins. A tie is played out in overtime quarters, with no card draws.

So a game is 4 quarters × 5 scoring rolls per coach, **20 scoring rolls per side**, plus strategy-card shot checks. A coach sees 7 + 3 + 3 + 3 = **16 strategy cards** per game.

## Hot and cold
- A natural 19–20 on a **scoring roll** gives a hot marker. A natural 1–2 gives a cold marker.
- A new marker of the opposite type cancels one existing marker instead of being added. Markers of the same type stack.
- Markers affect scoring rolls and shot checks only. (One rules section says markers don't apply to shot checks unless the card allows it. The shot-check section and glossary say they do apply. **Engine default: they apply**, and this can be toggled.)
- Benching a player removes all their markers.

## Shot checks and foul shots
- Roll d20, add the card's bonus and hot/cold modifiers, plus the 3PT Bonus on three-point checks. There is **no Speed/Power bonus**.
- The check succeeds if the total reaches the Shot Line threshold.
- **Foul shot:** a shot check worth 1 point with +10.
- Any number in the game that falls below 1 is treated as 1.

## Substitutions
- Allowed only at the start of a quarter, before any scoring roll. Players can also be moved to other legal positions.
- Procedure: both coaches pull their lineups, then place players alternately (this quarter's first player places first). Benched players lose their hot/cold markers.

## Double-teaming
- Declared at the start of a quarter, at most one per coach per quarter.
- A helper must be **adjacent** on the playmat (C–PF–SF–SG–PG). The helped player gets **+2 Speed and +2 Power on defense**. The helper gets **−4 Speed and −4 Power on defense**.

## Strategy-card timing rules
- Card requirements (for example "this player has more Power") are checked **when the card is played** and aren't undone by later cards.
- Cards that change the scoring result (for example +1 REB) apply after the chart lookup.
- If the deck runs out, there's no penalty; the coach simply stops drawing.
- Keywords (Dunk, 3 Point, Foul Shot, …) matter only to other cards that reference them.

## Original strategy card names (partial)
Confirmed names (numbers from TCDB and collector listings):
S01 3 Pointer, S02 Aggressive Play, S03 Alley-Oop, S04 And One!, S05 Blink and You'll Miss Him, S06 Brute Force, S07 Clean the Glass!, S08 Clutch Shot, S09 Double-Foul, S10 Drive the Lane, S14 He's Heating Up!, S19 Layup, S23 Run 'N Gun, S27 Take Two, S29 Tomahawk Dunk, S38 Good D!, S50 Turnover.

Likely other originals (from a fan recreation, unnumbered):
- **Offense:** Find the Open Man, From Way Downtown, Half-Court Set, Hot Hand, It's My Job…, Jumper, Killer Crossover, Outside Pick, Power Move, Rim Shaker, Scrapping in the Paint, Slam Dunk, Starting the Fast Break, Time Out, Wham-Bam Slam.
- **Defense:** All Over the Place, Anticipate the Pass, Boxing Out, Change in Strategy, Defense! Defense!, Defensive Stopper, Get the Crowd Into It, Good Position, Guard the Paint, Pick His Pocket, Play 'Em Tight, Quick Feet, Raising the Bar, Rejected!, Switching Strategies, Take the Charge, This Is My House, Tough Shot.

**UNKNOWN:** the rules text of every strategy card.

## Open data needs
1. **Rebound Track** point values per space, and how far the track runs.
2. **Assist Track** maximum.
3. **Player card samples** (about 15–20 spanning the Point Value range): Speed, Power, positions, chart rows and values, Shot Line, 3PT bonus and Point Value. Needed to anchor the power curve.
4. **Strategy card texts** (at least 10–15) to anchor the strength of the effects.
