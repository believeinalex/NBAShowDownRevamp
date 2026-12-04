# Handoff: Web Practice Tool (Play the Cube Against Bots)

> **Status (2026-12-04): MVP built and published.** See `web/README.md`. The scheduled builder session couldn't push, so the work was finished in the original session. The "Next, if time allows" list below is still open.

Written 2026-12-04 for a fresh agent. **Read this file, then `DESIGN_BRIEF.md`, `docs/how-to-play.md` and `docs/card-list.md`.** You don't need the earlier chat history.

## The goal

Build a browser tool where the user (and later their friends) can play NBA Showdown Cube games against the existing bots, to learn the rules and practice before the event.

- **Who:** the user is running a guys weekend at the end of January 2027. Friends will draft this cube in person.
- **Deadline:** print files are due **Jan 1, 2027**, so the tool should be usable well before then.
- **The brief:** the design brief asks for "shareable web pages … and a **bot simulator**". This tool is that simulator.

## Ground rules (from the user and the environment)

- **Branch:** develop and push only on `claude/affectionate-euler-kbhkmm`. Don't open a PR unless the user asks.
- **Commit trailers:** every commit message ends with:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_011a9Qp9emAFeMSoCuQW7zSj
  ```
  (Use whatever the session's own attribution reminder says if it differs.) Never put model identifiers in code, docs or commit text beyond that trailer.
- **Commit and push before you stop.** A stop hook enforces this.
- **Privacy:** the user's personal details never go into code, pages or external requests.
- **Settled decisions: don't reopen them.**
  - 2002 rules, with minimal changes.
  - Keep the original double team (helper −4/−4, helped +2/+2).
  - No cap on the matchup bonus.
  - Benching a player clears his markers (the user likes that tension).
  - **Rebound Track: 8 spaces each way, 1 point per space.**
  - **Assist Track: no maximum.**
  - Players stay as the projection sheet has them.
- **Art:** original card designs only. No NBA or team logos. Player photo slots stay blank.

## Repo map

| Path | What it is |
|---|---|
| `showdown/game.py` | Game loop (`Game`, `Side`, `Team`, `RollContext`), the `Bot` protocol, per-side `stats` counters |
| `showdown/rules.py` | `Rules` dataclass. The defaults are the live rules |
| `showdown/effects.py` | Strategy-card effects language (`Card`, `ShotCheck`, `QuarterBuff`, `If`, `Branch`, …) |
| `showdown/new_strategy.py` | The cube's **118 card designs (244 cards with copies)**, v4. `NEW_CARDS`, `BY_NAME`, `LANES`, `cube_list()` |
| `showdown/cards.py` | `PlayerCard` and `load_cards(csv)`; charts, Shot Line, 3PT, keywords |
| `showdown/bots.py` | `HeuristicBot`, which uses exact expectations over the d20. It's deterministic: no randomness of its own |
| `showdown/draft.py` | Draft bots (`DraftBot`), `make_packs`, `run_draft`, `build_roster`, `build_team`. **This is the only engine module using numpy** |
| `showdown/teambuild.py` | Cap rules (`CAP=5000`, `TOP5_CAP=4000`), `is_legal`, `can_field_lineup`, `random_roster` |
| `data/cube_players.csv` | **The 116-player cube**, made by `scripts/curate_cube.py` |
| `scripts/sim_lanes.py` | Lane gauntlet. `make_team(lane, seed)` builds a ready-made lane team (9-man roster plus a 25-card deck): a good source of practice opponents and preset decks |
| `scripts/sim_draft.py` | Full bot-draft simulation |
| `docs/how-to-play.md` | **Player-facing rules, v0.3.** The UI's rules help should match it |
| `docs/card-list.md` | Every card's printed text (regenerate with `python scripts/card_list.py`) |
| `analysis/playtest/round1`, `round2` | AI playtest reports. Round 2 is the most useful for UX pain points |
| `tests/` | 240 pytest tests: `python -m pytest -q` (about 9 s) |

## Engine facts that shape the design

1. **The engine is synchronous and asks bots for every decision.**
   - `Game.play()` runs a whole game and calls the side's bot whenever a choice is needed.
   - A human player is just another object implementing the `Bot` protocol in `showdown/game.py`. It has **10 decision points**:

   | Method | When it's called |
   |---|---|
   | `choose_lineup(game, side, quarter)` | Before each quarter: 5 players to positions (setup and substitutions) |
   | `choose_double_team(game, side)` | Q2 onward: `(helped_pos, helper_pos)` or `None`. Must be adjacent: C–PF–SF–SG–PG |
   | `choose_scorer(game, side)` | Pick which unused player rolls |
   | `choose_stat(game, side, pos)` | `"speed"` or `"power"` |
   | `choose_card(game, ctx, offense)` | One offense card on your turn, or one defense card on the opponent's. `None` to pass. Only cards where `card.can_play(View(ctx, offense))` is true are legal |
   | `choose_assists(game, ctx, natural)` | After seeing the natural roll: how many banked assists to spend |
   | `choose_discards(game, side, n, exclude)` | Discard costs, and the discard after a draw |
   | `choose_brute_force(game, side, max_discard, per_card)` | Rim Wrecker only |
   | `choose_foul_shooter(game, side)` | When a card lets you choose who shoots |
   | `choose_trade(game, ctx, pts, ast, reb)` | A card that trades a rebound for assists |

2. **All randomness comes from `game.rng`.** Same seed plus same decisions means the same game, which makes the replay design below possible.
3. **Speed:** about **15 ms per full bot-vs-bot game** in CPython. Expect it to be several times slower under Pyodide (WebAssembly).
4. **Cards can't be serialized.** They are Python objects whose conditions are lambdas, so the rules engine must stay in Python. Don't port 118 card definitions to JavaScript by hand.
5. **Display text:**
   - Card text is in `card.text`, and the player chart is in `PlayerCard.chart`.
   - `game.log_enabled=True` fills `game.events` with a readable turn log.
6. **File paths:** `load_cards` reads a CSV path, and `draft.load_power` reads `analysis/output/card_power.txt`. In the browser, write those files into the Pyodide filesystem first, or add loaders that take strings.

## Recommended architecture (spike it first)

**Pyodide in the browser, plus a "replay" HumanBot.** It's a static page with no server, and it reuses the real engine unchanged.

- **`HumanBot`** holds a list of decisions made so far.
  - When the engine calls a `choose_*` method, it returns the next recorded decision.
  - When the list runs out, it raises `NeedDecision(kind, options, context)`, describing the legal choices and what to show.
- **The JS loop:**
  1. Run `Game(...seed...).play()` inside Pyodide.
  2. Catch `NeedDecision` and render the choice.
  3. Append the user's answer.
  4. Re-run from the start with the same seed.
- **Why it works:** the engine is deterministic and fast, so replaying from the start is cheap (a few hundred decisions per game). It needs no refactor of the engine.
- **The bot side** is a normal `HeuristicBot`.
- **Showing state:** snapshot it at each `NeedDecision` (score, quarter, tracks, lineups, markers, hand, used players, quarter buffs, double teams, log) as plain dicts in the exception or through a helper.
- **Watch out:** pass a fresh `HeuristicBot` and a fresh `Game` each replay, and never keep state between runs outside the decision list.

**Fallback** if replay feels slow or awkward: turn `Game.play()` into a generator that `yield`s decision requests. That's a bigger refactor; keep all 240 tests green.

### Spike checklist (do this first, 30–60 min)

- [ ] **Pyodide loads** from an allowed CDN, for example `https://cdn.jsdelivr.net/npm/pyodide@<pinned version>/pyodide.js`. Use a version at least 2 weeks old.
- [ ] **The engine imports** with no extra packages. `game.py`, `bots.py`, `effects.py`, `new_strategy.py`, `cards.py`, `rules.py` and `teambuild.py` need only the standard library. The draft module needs numpy, which should be skipped or lazy-loaded for the MVP.
- [ ] **Speed:** time one full bot-vs-bot game in the browser.
- [ ] **Hosting:** decide where it lives.
  - **(a)** A claude.ai **Artifact**. Load the `artifact-design` skill first. Python sources go up as supporting files, or bundled into one JSON or text blob if `.py` isn't an accepted media type. Check that WebAssembly and the CDN work in the artifact sandbox.
  - **(b)** A static `web/` folder in the repo, which the user could host on GitHub Pages.
  - Prefer (a) if it works, because the user asked for shareable pages. Keep the source in `web/` in the repo either way.

## Suggested scope

### MVP: play one game against a bot
1. **Setup screen.**
   - Pick your team: a preset lane team from `scripts/sim_lanes.make_team(lane, seed)` (move that helper into `showdown/` so the web build doesn't import `scripts/`) or a random legal team.
   - Pick an opponent lane.
   - Pick a seed, or leave it random.
2. **Game screen.**
   - Both lineups face to face by position, showing for each player: cost, Speed/Power, chart, Shot Line, 3PT, keyword, markers, and whether he has rolled this quarter.
   - Score, quarter, Assist Track, the Rebound Track (−8…+8) and a turn log.
3. **A prompt for each decision**, showing only legal options:
   - **Matchup bonus preview:** for the chosen stat, show "you roll d20 + N".
   - **Card hints:** grey out unplayable cards, with the reason (the failed condition).
   - **Assist spending:** after the roll, show which chart row each extra assist reaches. This was the playtesters' favorite decision.
   - **Optional "coach hint"** toggle: show what `HeuristicBot` would pick. Its `card_gain` and expected-value helpers in `bots.py` already compute this.
4. **End screen:** box score from `res.box`, card usage, and "play again with the same seed".

### Next, if time allows
- **Sealed:** open 3 packs of 15 (`make_packs`), build a roster and a 25-card deck under the cap with live cap checks, then play.
- **Draft against 7 `DraftBot`s,** then build, then play. This needs numpy in Pyodide (`pyodide.loadPackage("numpy")`) or a numpy-free `best_five`.
- **A searchable card browser** for players and strategy cards.

## UX lessons from the playtests (`analysis/playtest/round2/`)

- **Spell out the step order.** Testers were often confused about:
  - when markers apply (cards resolve before the roll, and markers from them count);
  - when shot checks happen (before the scoring roll, and they never give markers);
  - when defense cards can be played (before the roll, so "on a big roll" isn't possible).

  A step indicator that follows the 9-step turn in `how-to-play.md` will help.
- **Double teams are the easiest trap.** Before the user confirms, show the net effect: "your helper's man gets +X".
- **Make "the stat condition compares the named stat" visible.** For example, "more Power" is checked even when rolling Speed.
- **Late quarters often have empty hands,** so show the hand size and the deck size.

## Current state, for reference

- **Lane balance** (v4 tuning): every lane is between 47.9% and 52.5% in the lane gauntlet, and between 48.5% and 51.7% in 8-player bot drafts. Details are in the "v4 tuning" section at the end of `docs/new-set-strategy.md`.
- **Backlog the user knows about** (not part of this task unless asked):
  - Rename Pick Six, Ice Water, Corner Three, Logo Three and Two-Way Contract.
  - Switch-D has only 3 offense copies.
  - Write a quick-reference sheet and a 2-player draft format.
  - Print templates.
  - The analysis web pages.

## Definition of done for this session

- **A playable link** (Artifact URL or repo path) where a full 4-quarter game against a bot runs end to end in the browser.
- **A test** that a scripted `HumanBot` reproduces a known bot-vs-bot game when given the same decisions. This guards the replay design.
- **All tests pass,** and the work is committed and pushed to the branch.
- **A short note to the user:** what works, how to open it, and what's next.
