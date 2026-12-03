# Strategy Card Power — Original 50 (simulation)

Script: `scripts/sim_original.py`. Full output: `analysis/output/sim_original_with_cards.txt`.

**Setup:** 80,000 games between random legal 5-man lineups (original players), each with a **random 40-card deck** (max 4 copies). A joint ridge regression of the final margin on player indicators and on the difference in deck card counts.

**How to read it:** "/copy" is the change in final margin for one more copy of a card in the deck, **relative to an average card**. About 40% of the deck is drawn in a game, so "/drawn" ≈ /copy ÷ 0.4. The standard error is about **±0.12 per copy**, so only gaps larger than about 0.25 are meaningful.

## Headline numbers
- **The average card is worth about 1 point of margin per draw.** Cards that are never played (0%) sit at about −0.3 to −0.5 per copy, which is the price of a blank. Average cards are about 0.4 per copy above that.
- **Top tier (about +1.4 to +2.0 per draw):**

  | Card | Why it's strong |
  |---|---|
  | Tomahawk Dunk | 2 points for any player; the discard cost is cheap because hands hold dead cards |
  | Drive the Lane | 2 foul shots plus a chance to give a cold marker |
  | This Is My House! | wipes out a scoring roll |
  | Outside Pick | +7 three-point shot check worth 3 |
  | Hot Hand | 3 foul shots |

- **Solid (about +0.5 to +0.9):** Tough Shot, Take Two, Switching Strategies, Run 'N Gun, 3 Pointer, From Way Downtown!
- **Dead in random decks (0–4% played):**

  | Cards | Condition the random decks can't meet |
  |---|---|
  | Brute Force, Rimshaker, Wham Bam Slam!, Alley-Oop (9%) | Power or Speed 15/16+; no player has 15+ Power in our 50-card sample |
  | Rejected!, Guard the Paint | Power 14+, or the 4 foul shots it gives away are too costly |
  | Defensive Stopper | no bench in these games |
  | All Over the Place | needs a double-team |
  | It's My Job, Double-Foul | the bots never judge them worth playing |

- **Starting the Fast Break is played 38% of the time but measures at about blank level.** Calibration (below) shows the bots value rebounds correctly, so this is a genuinely weak card, not a misplay.

## Players with cards in play
The correlation with printed cost holds at **r = 0.955** (0.958 without cards). The same players stand out as mispriced:
- **Underpriced:** Terry, Nash, Wesley, Hardaway
- **Overpriced:** Baron Davis, Mashburn, Finley, Walker

Baron Davis's 16 Speed doesn't earn its price with **random** decks. His payoff cards (Alley-Oop and the other 15+ cards) only show up through deliberate deckbuilding.

## Implications for the cube
1. **Build-around cards need enablers in the same lane.** Cards gated on 15+ Speed or Power are dead unless the cube has enough 15+ players. Make that a **deliberate, scarce tier** tied to the Heliocentric Star and Bully Ball lanes.
2. **Flat points with no conditions are the most efficient effect** (Tomahawk Dunk, foul shots, Run 'N Gun). Keep these at uncommon or rare, or attach real costs, so they don't become auto-picks.
3. **Cards that cancel a roll** (This Is My House!) and **−points cards** (Tough Shot) are the best defense. Defense cards that only add stats are weak (Good D!, Quick Feet).
4. **Situational cards that are never played** (bench-only, double-team-only) feel bad in Limited. Either make them reliable or give them a fallback mode.
5. **Offense beats defense in the 2002 set.** Roster-aware decks (below) are about 85% offense cards. If we want defense to be a real lane (Switch-Everything D), the new set's defense cards must be stronger than the originals.

## Bot calibration (`scripts/calibrate.py`, `scripts/head_to_head.py`)
Paired handicap experiments, 4,000 game pairs each, with common random numbers:

| Resource | Measured value | Bot setting |
|---|---|---|
| 1 rebound | **0.79 ± 0.004** points (the track maxes out, so less than 1) | `w_reb = 0.8` ✓ |
| 1 banked assist (at tip-off) | **1.05 ± 0.02** points | `assist_bank_value = 0.6` |
| +1 on one scoring roll | **0.41 ± 0.005** points | `stat_point_value = 0.3` |

Assists are worth about 2.5 times a flat +1 because they're spent exactly when they push a roll into the next chart row. Even so, a head-to-head sweep found the **current bot settings are the best tested**:
- Raising the assist-holding value makes bots hoard assists and lose about 0.45 points a game.
- Changes to the card-play threshold and stat-point value moved results by less than 0.1 points a game.

The spending threshold should sit below an assist's average value, so `0.6` stays.

## Roster-aware deckbuilding (`showdown/deckbuild.py`, `scripts/test_deckbuild.py`)
The deckbuilder plays 10 practice games, records each card's gain at every roll, then fills the deck greedily by the expected best gain over the window a card is held, with diminishing value for extra copies.

- **Built decks beat random decks by +12.7 ± 0.9 points a game (67% win rate)** in 960 mirror matches with the same roster on both sides.
- **The built decks converge on about 12 cards:** 4× each of Tomahawk Dunk, From Way Downtown!, 3 Pointer, Take Two and Tough Shot, plus Outside Pick, Run 'N Gun, Clutch Shot, Drive the Lane, He's Heating Up! and Jumper.
- **30 of the 50 cards were never chosen** for any of 24 random rosters. That includes all the 15+ build-arounds, because no sampled player has 15+ Power.

For the cube, these are the cards that would be first picks if reprinted as-is. Their power has to be spread across lanes, and the dead half of the set needs to become playable.

Not yet done: deliberate benching (the bots never set up Defensive Stopper). It's low value, since that card is weak anyway.
