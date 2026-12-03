# Power Curve — Original 2002 Cards

Data: `data/original_2002_cards.csv`, cards #1–50 (Hawks, Celtics, Hornets, Bulls, Cavaliers, Mavericks). Script: `analysis/power_curve.py`.
Assumption: Theo Ratliff's `16-19` row is read as `13-19`, to close a gap in his chart.

**Method:** for each card, compute the expected PTS, AST and REB per quarter over a d20 roll. This is done once with no bonus and once with a matchup bonus against a sample-average defender (Speed 8.5, Power 7.7, taking the better of the two stats). Then regress Point Value on those expectations.

## Findings

1. **Cost tracks expected output.** Expected PTS, AST and REB with the matchup bonus explain **R² ≈ 0.83** of Point Value (RMSE about 115 points, 50 cards). PTS alone explains about 0.67.
2. **Rebounds and assists carry real value, but the regression can't pin down their weights.** With 25 cards the best fit was 1 REB ≈ 2 PTS and 1 AST ≈ 1.25 PTS. With 50 cards it fell to 1.0 and 0.25. The simulator measures their value directly instead (below). Rebounds feed a quarterly winner-take-the-track swing, and assists are banked +1s to later rolls. The Rebound Track's point values are still unknown, and they set how much REB is really worth.
3. **There's a star premium.** Players over 800 (Walker, Mashburn, Davis) cost about 100–270 more than a linear fit predicts. The 4000-point cap on the top 5 exists to limit stacking them.
4. **Chart shape signals tier:**
   - **Stars (800+):** 5 rows, a **non-zero floor** (2–3 PTS even on a 1), and a 21+/22+/23+ ceiling row of 7–12 PTS.
   - **Starters (400–600):** 4 rows. Some have a floor (bigs at 1–2 PTS), and the top row is 5–9 PTS.
   - **Role/filler (10–300):** 4 rows, a dead first row (1-3 to 1-6 scores 0), and a top row of 3–5 PTS. The point value range runs very low (10–50), so cheap players can fill the cap.
5. **Speed and Power range from 3 to 16.** Guards are Speed-heavy (9–16 Speed, 2–7 Power), and bigs are Power-heavy (8–13 Power, 3–8 Speed). Wings are balanced at 10–13. A high primary stat matters because it's added directly to the roll against a weaker defender (Baron Davis at 16 Speed).
6. **The original set had mispricings.** Jason Terry (560) plays like an 850-point card. Potapenko and Vaughn are also cheap for their output. Kukoc looks overpriced on chart alone, but his **+6 3PT** bonus pays off through three-point strategy cards, which this model doesn't capture. The simulator can price these correctly.

## Implications for the revamp
- Keep the **three tiers of chart shape** (floor plus 5 rows for stars), so a player's tier is readable at a glance. That helps drafting.
- Use the simulator's **measured win contribution** to set Point Values, with this regression as the starting prior.
- Keep a deep pool of **very cheap players (10–150)**, so taking a star still leaves a legal roster under the cap. This creates the "stars vs. depth" draft tension.
- **3PT bonus** is a lane resource (Pace & Space) that is only valuable alongside three-point strategy cards, which is good archetype glue.

## Caveats
- The sample is 6 teams, 50 cards.
- The Rebound Track values are unknown.
- Strategy-card interactions aren't modeled.
- The matchup bonus uses a crude average defender.

## Simulator validation (engine v1)

`scripts/validate_original.py` played **40,000 games** between random legal 5-man lineups. It used the full rules (markers, assists, rebounds, double-teams) and **no strategy cards**, because their texts are unknown. It then fit each player's contribution to the final margin. Full output: `analysis/output/validate_original.txt`.

- **The simulated value matches the printed cost: r = 0.958, R² = 0.92.** The engine and bots reproduce Wizards' pricing well, so the same pipeline can price the new set.
- **Exchange rate:** about **25 cost points per +1 point of final margin**, with a 0-margin (average) player at about 380.
- **Mispricings in the original:**
  - **Underpriced:** Jason Terry (−176), Steve Nash (−111), Tim Hardaway (−110), David Wesley (−103). These are efficient scoring guards.
  - **Overpriced:** Baron Davis (+209), Mashburn (+170), Finley (+158). That's consistent with a deliberate **star premium** (and perhaps a premium on Speed for strategy cards, which this sim doesn't play).
- **The cheap end is compressed.** Costs can't go below about 10, so the worst players (Moiso, Ollie) are "overpriced" relative to a linear fit. Pricing is convex at both ends.

Assumptions to revisit: Rebound Track = 1 point per space from center, Assist Track max 10, and the Shot Line defaults to the second-highest row.
