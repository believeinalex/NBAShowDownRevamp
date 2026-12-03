# New Set — Player Cards (v1, unpriced → priced)

Source: `data/nba_source_sheet.csv` (2026-27 projections, 456 players). Builder: `scripts/build_players.py`. Pricing: `scripts/price_players.py`. Output: **`data/new_players.csv`** (228 cards). Full price list: `analysis/output/price_players.txt`. Build details per player: `analysis/output/build_players_report.txt`.

## Pricing method
The 228 new cards and the 50 original cards were simulated in **one shared pool**: 120,000 games with random legal lineups and random 40-card decks of the original strategy cards. Wizards' own price curve (printed cost vs. simulated value, a monotone quadratic) was fitted on the originals and applied to the new cards. It matches the original prices at **r = 0.959**.

## Result: the same economy as 2002

| Percentile | Min | 10th | 25th | Median | 75th | 90th | Max |
|---|---|---|---|---|---|---|---|
| New set | 10 | 50 | 150 | 285 | 580 | 833 | **1620** |
| 2002 sample | 10 | 50 | 138 | 345 | 545 | 809 | 1070 |

- **The top five go beyond the old ceiling:** Wembanyama 1620, Jokic 1550, Doncic 1540, Giannis 1400, Cunningham 1390. Any three of them total more than 4000, so the top-5 cap forces a choice between them.
- **28 cards cost 800+, and 59 cost 150 or less,** so there's plenty of cheap depth for filling out a roster.

## Known issues to address in curation
1. **Defenders are undervalued.** The sheet has no defensive metric beyond steals and blocks, so elite perimeter stoppers come out with low Speed/Power and cost 10. Examples: Herbert Jones (S8 P2), Lu Dort, Marcus Smart. **Proposal:** a hand-made defensive reputation list (+Speed for perimeter stoppers, +Power for rim protectors), which also supports the Switch-Everything D lane.
2. **Projections with few games** pull down players who are good when healthy (Curry, Embiid). **Proposal:** rate on per-game rates with the minutes floor, and use games played only to pick the pool.
3. **Some projections look low** (DeRozan at 10, Bridges at S6 P5). Flagged for review rather than overridden.
4. **Prices assume the original strategy cards** in random decks. Re-price once the new strategy set exists.
