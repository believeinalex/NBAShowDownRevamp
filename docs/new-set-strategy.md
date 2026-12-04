# New Strategy Cards — v4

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

## v4 tuning (after playtest round 2)

**Core rules set by the designer (unchanged by tuning):**
- **Rebound Track:** 8 spaces each way, 1 point per space.
- **Assist Track:** no maximum.
- **Everything else:** as in the 2002 rules.

**New tools:**
- **`scripts/sim_lanes.py`** (lane gauntlet). Forced-lane teams (20 per lane, plus a lane-agnostic "good stuff" baseline) play a full round robin of 38,920 games. It reports:
  - the lane matrix;
  - game flow: card use, empty hands, rebound points, assists;
  - each card's play rate (the share of drawn copies that ever get played), measured in decks of its own lane.
- **`scripts/card_list.py`** writes `docs/card-list.md`, the printed text of every card.

**The cube** (`scripts/curate_cube.py` v2) fixes the missing-stars bug:
- It now holds every player costing 600+ (56 players: Brunson, Booker, Jaylen Brown, Sengün, Sabonis and the rest are back).
- Keyword players: 16–21 per keyword, chosen by value for cost, half of them cheap.
- Positions: 24+ PG-eligible and 24+ C-eligible.

### Baseline: v3 cards under the new rules (same sim settings as the result)

| | Pace & Space | Bully Ball | Heliocentric | Switch-D | Heat Check | Deep Bench | Good stuff |
|---|---|---|---|---|---|---|---|
| Lane gauntlet win% | 53.6 | 48.5 | 49.4 | 54.2 | 47.9 | 48.4 | 48.1 |

**Dead cards** (in their own lane's decks, played under half the time they're drawn): Star Treatment, Open Look, MVP Mode, Weak-Side Help, Junkyard Dog, Poster Dunk.

A first gauntlet pass with harsher drafting tilts had Heat Check at 42% and Deep Bench at 35%, because it forced cheap players into the lineup. Its numbers aren't comparable to the table above.

### Changes (`showdown/new_strategy.py`)

- **Pace & Space** (too strong):
  - Gravity and Spacing: +2 → +1 to the other players.
  - Splash: +5 → +4.
- **Bully Ball:**
  - Size Advantage and Poster Dunk: the Power 15+ checks become Power 13+. Only 5 cube players have Power 15+; 14 have 13+. Poster Dunk also works for any Bruiser.
  - Bully Drive needs 2+ more Power (was 3+).
  - Drop Step: +2 → +3.
- **Heliocentric** (fewer superstar-only cards, more teammate payoffs):
  - MVP Mode and The Closer: franchise player only. The superstar part is now a bonus.
  - Point God: franchise player *or* Speed 15+.
  - Open Look and Star Treatment now pay off a **teammate** of the franchise player, with more if that franchise player is a superstar.
- **Switch-D:**
  - Switch: +3/+3 becomes +2/+2, or +3/+3 on a Stopper.
  - Contest needs a Stopper or a stat edge.
  - Lockdown Defender: +3/+3 → +2/+2.
  - The lane gets offense: **Pick Six** becomes an offense card (steal and score 2; Stoppers +2 to the roll), and **Weak-Side Help** is replaced by the offense card **Stops to Starts**.
- **Heat Check** (every conditional card gets a floor):
  - Catch Fire: +2 to the roll, hot on 15–20.
  - Feeling It: +1, or +3 if hot.
  - Ice Water: −1, plus a cold marker if the shooter is hot.
  - Can't Miss and Hot Streak no longer require heat.
  - The Microwave card: +2 to the roll, hot on 11–20 (a reliable enabler).
  - On Fire: +3, hot on 13–20.
  - Rhythm: +2, hot on 17–20.
  - Heat Wave needs no Microwave on the court.
  - Kill the Momentum: no discard cost, −2 points.
  - Cool Down also works against the franchise player.
  - Instant Heat works on anyone.
- **Deep Bench** (defense that can guard stars, fewer hard gates):
  - Bench Mob and Energy Guy work on anyone, and better on a role player.
  - Rotation works on anyone.
  - Junkyard Dog: −3 with no Power check.
  - Deep Rotation and Role Players Win Rings: +1 to everyone, +3 to role players, with no gate.
  - Sixth Man of the Year: no 2-role-player gate.
  - Second Unit: +2, or +4 and +1 Assist on a role player.
  - Spark Plug: +5.
- **Tested and rejected:** an absolute definition of role player (cost 400 or less). It made Deep Bench worse (41%), so the relative definition (at most half your franchise player) stays.

### Result

| | Pace & Space | Bully Ball | Heliocentric | Switch-D | Heat Check | Deep Bench | Good stuff |
|---|---|---|---|---|---|---|---|
| Lane gauntlet win% | 50.2 | 47.9 | 49.1 | 52.5 | 51.1 | 49.6 | 49.6 |
| 8-player bot drafts, win% (150 drafts) | 49.2 | 48.5 | 50.8 | 51.7 | 50.2 | 49.7 | |
| 4-player bot drafts, win% (150 drafts, ±4) | 48.4 | 48.2 | 47.3 | 52.2 | 49.5 | 53.3 | |

- **Dead cards:** 6 lane cards were dead, and now none are. Stunt never makes a Pace & Space deck in the sim, so it has no play rate in either run.
- **Spread:** in the gauntlet it narrowed from 47.9–54.2 to 47.9–52.5. In the 8-player drafts it went from 46.9–52.1 (the v3 cube) to 48.5–51.7.
- **Still clunky (55–70%):** Spacing, No Easy Buckets, Sixth Man of the Year, Isolation, and the franchise-only Heliocentric cards (the star rolls only 4 times a game).
- **Sim caveats:**
  - Gauntlet teams follow scripted drafting tilts: Heliocentric and Deep Bench drafters take one star; Heat Check drafters only lean toward Microwave players, because those are cheap bench scorers.
  - The team with more rebound points wins about 81% of games where rebound points differ. That is mostly a symptom of the stronger team, not the cause.
- **Bot drafters still don't gain from committing to a lane.** In 8-player drafts, two-lane decks win 49–50%, mixed decks about 52%. Forced lanes do match or beat the good-stuff baseline in the gauntlet.
