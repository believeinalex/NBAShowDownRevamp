# New Strategy Cards — v1

Code: `showdown/new_strategy.py` · Power script: `scripts/card_power.py` · Output: `analysis/output/card_power.txt`

## Structure

| Lane | Code | Theme | Player hook |
|---|---|---|---|
| Neutral | N | Glue any deck can play | — |
| Pace & Space | P | 3-point shot checks | **Sniper** |
| Bully Ball | B | Power, rebounds, 15+ Power dunks | **Bruiser** |
| Heliocentric Star | H | Franchise player (the most expensive player on your court), assists | cost |
| Switch-Everything D | D | Strong defense (the 2002 set's defense was weak) | **Stopper** |
| Heat Check | M | Hot markers | **Microwave** |
| Deep Bench | E | Cheap players (cost 250 or less), bench depth | cost |

- **88 designs**: 16 Neutral (6 common, 6 uncommon, 4 rare) and 12 per lane (4/4/4).
- **Cube copies**: common ×3, uncommon ×2, rare ×1, for **178 strategy cards**. The target is about 240, so v2 adds cards.
- **Keywords** (`scripts/assign_keywords.py`), on about 108 of the 228 players:

  | Keyword | Rule |
  |---|---|
  | Stopper | Defense bump of 2 or more |
  | Sniper | 3PT +5, or +4 with a Shot Line of 15 or lower |
  | Bruiser | Power 12+ and rebound output in the top quarter |
  | Microwave | Under 30 MPG and an above-median points-per-minute rate |

## How power is measured

Lane-leaning legal rosters (8 players, 5000 cap, top 5 at most 4000) play practice games against rosters from other lanes. At every scoring roll, the bot computes what each card would gain if played (its exact expectation). A card's **power** is its expected best gain over the 8 opportunities a held card waits for (the same measure the deckbuilder uses). **In-lane** means rosters built for the card's lane; **off-lane** means everyone else.

The power targets come from the 2002 analysis, where an average card was worth about 1 point and the top cards about 2 points per draw:

| Rarity | Target power |
|---|---|
| Common | 0.8–2.0 |
| Uncommon | 1.2–2.6 |
| Rare | 1.6–3.4 |

## What the first pass found

**A guaranteed hot marker is worth 6–8 points.** It adds +4 to every remaining roll by that player, about 4 rolls in a game. The 2002 set only handed out markers at about 25% odds (He's Heating Up!), and that is why. In v0, On Fire (2 markers) measured 16 and Heat Wave 19. Every marker card now rolls for its marker (typically 15–20 or 16–20).

Other changes from that pass:
- Wipe-out defense (no points) went to −3 points or picked up a discard cost.
- Three-point bonuses were trimmed.
- Lane-wide quarter buffs were cut from +2/+3 to +1/+2.
- Weak cards got a fallback: Wall Up adds a Rebound, Shake It Off gives +2 to the roll, and Legacy Game now works from Q3.

## v1 result (12 rosters × 8 games per lane)

| Lane | Mean in-lane power |
|---|---|
| Neutral | 1.81 |
| Pace & Space | 2.36 |
| Bully Ball | 2.20 |
| Heliocentric Star | 1.84 |
| Switch-Everything D | 2.50 |
| Heat Check | 2.47 |
| Deep Bench | 2.19 |

Open items for v2:
- **Rares still slightly high:** about 3.6–4.3 for Splash Brothers, DPOY, On Fire, Heat Wave, Chase-Down Block, Pick Six and Kill the Momentum. That is acceptable for lane payoffs and is the next trim.
- **Rares that aren't lane-specific:** many generic rares (Pick Six, Chase-Down Block, Heat Wave, MVP Mode) play as well off-lane. They need lane hooks so drafters are pulled into lanes.
- **Heliocentric** is the weakest lane, because every team has a franchise player, so its cards aren't really gated.
- **Transition Bucket** reads as weak. The bot values a discard at a full card, and in the 2002 sim the same template (Tomahawk Dunk) was a top card, so the bot probably undervalues it.
- **Re-check everything** against the final player prices (the re-price is pending).
