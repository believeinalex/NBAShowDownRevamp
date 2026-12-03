# Draft Simulation — first results

Code: `showdown/draft.py` (draft bots and post-draft building) · `scripts/sim_draft.py` (runner) · `scripts/curate_cube.py` (player cube)
Output: `analysis/output/sim_draft_8p.txt`, `analysis/output/sim_draft_4p.txt`

## The cube

**116 players** (`data/cube_players.csv`, a first pass meant for hand edits) plus **244 strategy cards** = **360 cards**, which is 8 drafters × 3 packs × 15.

- Every player costing 900+ is in (18 of them); they drive the Heliocentric lane.
- 12 players per keyword (Sniper, Bruiser, Stopper, Microwave), spread across costs.
- The rest are spread across costs, with at least 24 C-eligible and 24 PG-eligible players.
- A 4-drafter pod uses a random 180-card subset with the same player/strategy ratio.

## How the bots draft

- **Players:** valued by how much they raise the best possible starting five (the sum of `sim_value` under the 4000 top-5 cap). They get a bonus when they feed a lane the bot is drafting.
- **Strategy cards:** valued by measured power (`analysis/output/card_power.txt`). The bot interpolates between off-lane and in-lane power according to how well its picks so far fit that lane.
- **Commitment:** each bot gets a random level (0, 0.5, 1 or 2). From pick 8 on, that amount is subtracted from cards outside its top two lanes. This tests whether committing pays.
- **Needs:** the bots also track position needs (PG and C) and how many players and cards they still need.

**After the draft,** each bot tries a plain roster plus lane-leaning rosters for its two main lanes. For each, it builds a 25-card deck with the roster-aware deckbuilder, then keeps whichever roster+deck scores highest. Then the bots play a round robin.

## What the first sims found (and what changed)

1. **Deep Bench was a trap (40% win rate).** Its cards needed players costing 250 or less on the court. Those players are fairly priced, so under the 4000 top-5 cap a stars-and-scrubs lineup is worth about 28 margin points less than a balanced one. Real Deep Bench decks fielded about 0.5 cheap starters, so their cards were dead. (The earlier card-power test had stuffed rosters with cheap players, which hid this.)
   **Fix:** Deep Bench now keys on **role players**: a player who costs at most half of your franchise player (the most expensive player on your court). Normal lineups have these, and a superstar build has more of them. The weakest Deep Bench cards also got small buffs. Result: 40% → about 49%.
2. **Rosters now match the deck.** At first the roster builder ignored the deck. Building rosters for the deck's lanes is now part of the bot.

## Current results (v3 cards)

**8 drafters, 150 drafts, 1196 decks, 2 games per pair:**

| Primary lane | Decks | Win % | ± (95%) |
|---|---|---|---|
| Pace & Space | 223 | 50.1 | 1.8 |
| Bully Ball | 217 | 52.1 | 1.8 |
| Heliocentric Star | 97 | 50.6 | 2.7 |
| Switch-Everything D | 214 | 51.8 | 1.8 |
| Heat Check | 204 | **46.9** | 1.8 |
| Deep Bench | 241 | 48.7 | 1.7 |

**4 drafters, 120 drafts:** every lane lands between 46.9% and 52.1%.

**Strategy-card outliers (8-drafter sim):**

| | Cards |
|---|---|
| Highest win % among decks playing it | No Easy Buckets 59.9, MVP Mode 57.9, Twin Towers 56.6, Shut Down 56.4, Open Look 56.3 |
| Lowest win % | Transition Bucket 45.2, Instant Heat 46.0, Microwave 46.1, On Fire 47.4 |

The low end is mostly hot-marker cards. The power measure (and the playing bot) seem to **overvalue hot markers**: the cards rate high on paper, but decks playing them win less.

**Players:** cheap bench players drafted last (Landry Shamet 60.7%, Kingston Flemings 57.5%) win more than expected. This suggests the floor of the price curve (10–30) is a bit too cheap. Worth watching.

## Does committing to a lane pay? Not yet.

Win rate is flat across how much of the deck comes from the bot's two main lanes: 47–52% in every band, with no upward trend. The same is true across bot commitment levels. Lanes give decks flavor, but the payoff for staying in a lane is still too small compared with taking the best card. In a human cube, that pull is what makes the draft fun.

## Next steps

- **Make lane payoffs pay:** more commons and uncommons scaled by keyword, and bigger in-lane versus off-lane gaps on rares, until committed decks win noticeably more (about 53–55%).
- **Recalibrate hot markers** in the bot and the power measure (compare against the 2002 regression for He's Heating Up!), then buff Heat Check.
- **Trim the top defense rares:** No Easy Buckets and Shut Down.
- **2-player format:** Grid or Winston draft, not built yet.
- **Note:** a few builds fail (about 0.3%) when a bot drafts too few players. At the table, a "Replacement player" stack (like basic lands) would solve this.
