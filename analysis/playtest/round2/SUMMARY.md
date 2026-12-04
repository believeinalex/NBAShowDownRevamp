# Playtest Round 2: Archetype Gauntlet

Six AI testers each drafted to force one lane, then built a roster, a 25-card deck and a written playbook (see `builds/`).

Each tester then hosted one full four-quarter game with real dice. The host coached its own team, and coached the opposing team strictly by that team's playbook. Afterwards, the opposing team's drafter read the log and reacted (`reactions.md`).

Rules were v0.2 of `docs/how-to-play.md`.

## Results

| Game (host first) | Score | Rebound points | Deciding factor |
|---|---|---|---|
| Bully Ball vs Heliocentric | **124**–95 | 19–0 | Rebounds; Gillespie (Power 3) on Cade; a bad double team |
| Switch-D vs Heat Check | **99**–85 | 7–6 | DPOY's cold marker on Tatum; Heat Check's dead hand |
| Heliocentric vs Switch-D | **104**–87 | 11–6 | Switch-D's deck ran dry, and a forced substitution gave Wemby +9 |
| Heat Check vs Deep Bench | **129**–97 | 7–1 | Shake It Off and Hot Streak on Towns; no star for Deep Bench |
| Deep Bench vs Pace & Space | **101**–92 | 8–1 | Q4 assist dump plus a maxed rebound track; Pace & Space out of cards |
| Pace & Space vs Bully Ball | 124–**135** | 1–13 | Rebounds (+12 net was the whole margin) |

**Records:**
- Bully Ball 2–0.
- Heliocentric, Switch-D, Heat Check and Deep Bench 1–1 each.
- Pace & Space 0–2.

This is one game per pairing, so it's anecdotal. Rebounds stand out, though: the team with more rebound points won **6 of 6**.

## Findings

### 1. The rebound track is the strongest force in the game
- The rebound winner won every game, by margins of +19, +12, +7, +5 and +6.
- Bully Ball's rebound cards (Crash the Glass, Bash Brothers, Glass Eater) were among the top performers in both its games.
- Small-ball lanes (Pace & Space, Heliocentric's cheap cast) pay a hidden 3–6-point tax every quarter.
- The values of 1 point per space and up to 6 are still **our assumption**, not known 2002 values. Round 1 flagged this too. Possible fixes:
  - Score half the spaces, rounded down.
  - Cap at 3–4 points.
  - Give each lane a rebound card.

### 2. Banked assists are the best "card" in every deck
- Every game had a 4–10 assist dump that jumped a chart row.
- Players called it the most fun decision.
- Most tracks sat **capped at 10** for long stretches; Pace & Space and Bully Ball each lost about 10 assists to the cap. That made the *Heliocentric* assist card dead.
- **Options:**
  - Raise the cap to 15.
  - Let a capped player bank the overflow as a point.
  - Leave it alone; a full track is itself a decision ("spend now").

### 3. Hands run dry; lanes go quiet after Q2
- 16 cards seen against 20 turns on each side of the ball.
- Switch-D (a card every defensive turn) and Pace & Space (19 offense cards) were empty by Q2 or Q3.
- About a third to half of turns were "roll, read the chart."
- **Fixes:**
  - Draw 4 between quarters instead of 3.
  - Add more card draw to the lanes that burn cards.
  - Teach players to save cards for the stars.

### 4. Conditional cards clog hands
- **Heat Check:**
  - It passed on about 12 of 20 offense turns.
  - Its anti-heat defense (Ice Water, Cool Down ×2, Kill the Momentum) was completely dead against a team that never got hot.
  - Catch Fire went 0 for 6 across both games.
- **Deep Bench:** its role-gated defense (Bench Mob, Energy Guy, Junkyard Dog, Rotation) can't reach the opponent's star, because stars are guarded by non-role players.
- **Pace & Space:** "more Speed" cards (Pull-Up Three, Stunt, Run Them Off the Line) were dead in an equal-Speed matchup.
- **Heliocentric:** about half the lane needs the star, who rolls only 4 times a game. Star cards piled up and were discarded.

### 5. Shot checks and foul shots ignore defense
- Superstar Whistle, Unconscious, Instant Offense and Moreyball all scored through Switch-D's best cards.
- That is good design: it gives every lane an answer to lockdown. But Switch-D has no counter. A suggested common card: *Close Out*, "opposing shot checks and foul shots −4 this turn."

### 6. Lane-by-lane

| Lane | Plan happened? | Best cards | Problems |
|---|---|---|---|
| Pace & Space | Partly. The engine was Speed vs slow bigs, not threes | Gravity, Spacing, Five-Out, Swing Swing | Only 2 PG-only Snipers plus Hauser (a liability); no rebounds; empty hand by Q3 |
| Bully Ball | Yes (rebounds) | Bully Drive, Glass Eater, Bash Brothers, Wall Up | Power 15+ cards dead (few Power 15 players in the cube); Twin Towers never drawn |
| Heliocentric | Yes when the star hits | Superstar Whistle, The Closer, Transition Bucket (outlet) | Too many star-only cards; weak PG; can't rebound; Isolation absorbed by defense buffs |
| Switch-D | Q1 lockdowns (held teams to 7 and 17) | DPOY, SCV, No Easy Buckets, Switch Everything | Runs dry; no offense; Pick Six and Hustle Play weak; no answer to shot checks |
| Heat Check | When heat lands it snowballs (Towns 29) | Shake It Off, Cool Down, the Microwave card | Enablers fire 15–25% of the time; anti-heat cards dead against cold lanes |
| Deep Bench | Partly. Harden plus base stats | Fresh Legs, Sixth Man of the Year, Spark Plug, Full-Court Press | No star means no matchup edges; defense too small and role-gated |

### 7. The double team is a trap with fixed playbooks
- In 5 of 6 games a scripted double team backfired.
- **The common pattern:** a big or a starter helps, then his own man gets +6 to +12.
- **When it worked:** only when the helper guarded a non-scorer (Curry helping while guarding White or Sharpe).
- **Conclusion:** this is a skill decision, not a broken rule. The original −4/−4 stays per the designer's call. Teaching material should say: *help only when your helper's man can't score*.

### 8. Scripted playbooks distort results
Several losses traced back to the losing side's own playbook, not the cards:
- "Wemby uses Power" (it should be Speed against slow centers).
- "Always double."
- A substitution with no fallback (Claxton on Wemby).
- Conflicting substitution rules.
- Conditions only known after the roll ("Isolation when 1–2 short of a row").

Next round's testers should get a judgment-based coach and not a script.

## Rules questions raised (for v0.3 of the sheet)
1. **Double teams in Q1:** none. Say it explicitly; two testers (Heliocentric and Pace & Space) used them by mistake.
2. **Stat conditions:** they compare the named stat regardless of the stat chosen ("more Power" while rolling Speed). Make this general, not just for Speed.
3. **Ties:** "more Speed" on a tie isn't met.
4. **"+1 Assist" on a shot-check card:** does it apply only if the check is made (Relocation)?
5. **"Your other players"** (Spacing) excludes this player.
6. **Helper penalty below 0** (Power 2 − 4): floor it at 0.
7. **Wall Up and Box Out** are playable when the shooter rolls Speed (only the rebound counts).
8. **Spending assists** when already on the top row: legal but pointless.
9. **Timeout's draw-then-discard** happens immediately.

## Card changes suggested by testers (not yet applied)
- **Heat Check:**
  - Catch Fire: "+2 to the roll; 16–20 hot."
  - Cool Down: "a hot player OR the franchise player."
  - Add a guaranteed enabler: "this player gets a hot marker; discard a card."
- **Switch-D:**
  - New common *Close Out* (shot checks −4).
  - Pick Six: "if more Speed or Power."
  - Give the lane offense (from Round 1).
- **Deep Bench:**
  - Role-gated defense also counts when "a role-player teammate is adjacent."
  - Bench Mob −2.
  - Junkyard Dog: "−3, no Power condition."
- **Pace & Space:**
  - Pull-Up Three: "equal or more Speed."
  - Add a draw card.
  - Add Sniper wings and centers to the cube.
- **Heliocentric:** swap some star-only cards for teammate payoffs (Open Look, Hockey Assist, Heliocentric style).
- **Bully Ball:** more mid-cost Power 15 players in the cube, so Poster Dunk and Size Advantage live.

## Fun
- **Every tester said they'd play again.**
- **Peak moments:**
  - Natural 20s.
  - Assist dumps to jump a row.
  - The star's big turns (The Closer, Whistle).
  - Comebacks.
  - The Q1 lockdown.
  - A cold star flipping hot with Shake It Off.
- **Dead air:**
  - Cheap guard vs Stopper turns.
  - Empty hands late.
  - Capped tracks.
  - Automatic rebound scoring.
