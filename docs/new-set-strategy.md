# New Strategy Cards — v3

Code: `showdown/new_strategy.py` · Power script: `scripts/card_power.py` · Output: `analysis/output/card_power.txt`

## Structure

| Lane | Code | Theme | Player hook |
|---|---|---|---|
| Neutral | N | Glue any deck can play | — |
| Pace & Space | P | 3-point shot checks | **Sniper** |
| Bully Ball | B | Power, rebounds, 15+ Power dunks | **Bruiser** |
| Heliocentric Star | H | Franchise player (the most expensive player on your court); **superstar** = a franchise player costing at least twice any teammate on the court | cost |
| Switch-Everything D | D | Strong defense (the 2002 set's defense was weak) | **Stopper** |
| Heat Check | M | Hot markers | **Microwave** |
| Deep Bench | E | **Role players** (cost at most half your franchise player), bench depth. v3 changed this from "cost 250 or less"; see `docs/draft-sim.md` | cost |

- **118 designs**: 16 Neutral (6 common, 6 uncommon, 4 rare) and 17 per lane (6/6/5).
- **Cube copies**: common ×3, uncommon ×2, rare ×1, for **244 strategy cards**, which meets the 8-drafter target of about 240.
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

## v2 changes

- **Lane hooks on rares.** Generic rares now need their lane to reach full strength:
  - Chase-Down Block and Pick Six reward Stoppers.
  - On Fire needs a Microwave or a hot player; Heat Wave needs a Microwave on the court.
  - Logo Three is Sniper only.
  - Sixth Man of the Year needs 2+ cheap players on the court.
  - Kill the Momentum costs 2 discards.
- **Superstar hook for Heliocentric.** Isolation, Takeover, Superstar Whistle and Legacy Game scale up for a superstar. MVP Mode, Star Treatment and The Closer require one. Open Look rewards the teammates of a superstar. This gives the lane a real deckbuilding cost: one star plus a cheap supporting cast.
- **30 new designs** (2 commons, 2 uncommons and 1 rare per lane). They are mostly keyword-scaled commons ("+X; more if a Sniper or Bruiser or Stopper") and court-count payoffs ("2+ Snipers", "2+ Stoppers", "3+ cheap players").

## v2 result (final prices, 16 rosters × 8 games per lane)

| Lane | Mean in-lane power |
|---|---|
| Neutral | 1.83 |
| Pace & Space | 2.28 |
| Bully Ball | 2.09 |
| Heliocentric Star | 1.88 |
| Switch-Everything D | 2.41 |
| Heat Check | 2.22 |
| Deep Bench | 2.12 |

Most lane rares are now worth about 1 point or less off-lane (for example MVP Mode 0.45, No Easy Buckets 0.44, Splash Brothers 0.88, DPOY 1.02), so they pull drafters into lanes.

Open items:
- **Rares above target:** the top rares sit at 3.5–4.1 (Splash Brothers 4.09, Heat Wave 3.89, No Easy Buckets 3.88). That's acceptable for build-around payoffs; the plan is to confirm with full simulated drafts before trimming further.
- **Cards that work in any lane:** about 50 cards play as well off-lane, mostly commons and Neutral glue. That's intended for commons, but Catch Fire and Sixth Man of the Year are still a bit generic.
- **Transition Bucket** reads as weak. The bot values a discard at a full card, and in the 2002 sim the same template (Tomahawk Dunk) was a top card, so the bot probably undervalues it.
- **Next step:** draft bots and full simulated drafts to measure lane win rates, not just card power.
