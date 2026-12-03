# NBA Showdown Revamp — Design Brief

A fan-made, print-and-play cube for NBA Showdown, built from the current NBA rosters and designed to be drafted like a Magic: The Gathering cube.

**Event:** guys weekend, end of January 2027
**Deadline:** final print files ready by **Jan 1, 2027** (online printer, about 2–3 weeks to ship)

## Locked decisions

| Area | Decision |
|---|---|
| Rules baseline | NBA Showdown **2002** rules (the only edition; see `docs/rules-spec.md`), with minimal changes |
| Salary cap | Draft freely, then build a lineup under the **5000-point cap** (as in MTG, where you draft 45 and play 40) |
| Stats source | The **2026-27 projection sheet** you supplied (`data/nba_source_sheet.csv`: 456 players with per-season projections and current teams). It replaced the 2025-26 actuals originally planned. |
| Pod size | Designed for **8 drafters**, with alternate rules for **4** and **2** (for example, Grid or Winston draft) |
| Archetypes | **Playstyle lanes** (starting idea: Pace & Space, Bully Ball, Switch-Everything D, Heliocentric Star, Deep Bench) |
| Player pool | About 120 players, **curated** for archetype fit and a **wide spread of point values** so the cap creates real choices |
| Singleton | One of each player; common strategy cards can have 2–3 copies |
| New mechanics | **Light keywords** tied to lanes, on about a third of the players; the game stays Showdown at heart |
| Card mix | To be tuned from the analysis. Starting target per drafter: about 15 players and 30 strategy cards (rosters run 5–8 players; you start with 7 strategy cards and draw about 9 more each game) |
| Art | Original card design with a **blank photo slot** for the owner to fill for private use. No official NBA or team logos |
| Print | **Online card printer**: individual card images with bleed, plus a card back |
| Review | Data and scripts in this repo, shareable web pages for the analysis and a card browser, and a **bot simulator** |

## Cube math

- 8 drafters × 45 picks = **360 cards**, about 120 players and 240 strategy cards
- With 4 drafters, draft 3 packs of 15 from a shuffled 180-card subset
- With 2 drafters, use a Grid or Winston draft from a subset (rules to be written)

## Workstreams and timeline

1. **Research (Dec 3–9):** reconstruct the '04-05 rules (deck size, draws, shot chart, fatigue, strategy-card timing). Build a dataset of the original cards. Analyze point cost versus stats to find the power curve, and sort the strategy cards into types.
2. **Engine and simulator (Dec 7–16):** a rules engine with bots that build lineups under the cap, play the game, and draft. First check: the simulated results for original cards should track their printed point costs.
3. **Card design (Dec 10–20):** a formula turning 2025-26 stats into ratings, fitted to the original curve. Then the 120 players, about 240 strategy cards, and the keywords and lanes. **Roster lock about Dec 20**, so trades after that date are ignored.
4. **Balance (Dec 18–28):** simulated drafts and lane win rates, then cost tweaks. Optional group playtest with a home-printed prototype.
5. **Print (Dec 28–Jan 1):** card renderer, printer-ready images with bleed, card back, and a rules and draft sheet.

## Open questions

- The exact '04-05 strategy deck size and draw rules. Research will settle this, and it decides the player/strategy ratio.
- Match format at the event: game length, and round-robin or bracket.
- Final list of lanes and keywords, which comes out of the analysis.
- Must-include players from the group, if any.
