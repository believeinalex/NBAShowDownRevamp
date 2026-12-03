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

- **Starting the Fast Break is played 38% of the time but measures negative.** The bots probably undervalue rebounds when trading one for 2 assists. Bot calibration item: the measured value of a rebound looks higher than `w_reb = 0.8`.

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
5. **The bots need tuning before they can price the new set:** the value of a rebound, deliberate benching (Defensive Stopper), quarter-long plays (It's My Job, De-fense!), and deck-aware drafting.
