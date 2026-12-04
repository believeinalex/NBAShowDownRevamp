# Web practice tool

Play a full NBA Showdown Cube game against the heuristic bot in the browser.

- **Live page:** https://claude.ai/artifact/ESmnSPbAkbUiNSTXeCM3o7 (private until shared from its Share menu)
- **How it works:** the real Python engine runs in the browser via Pyodide 0.26.4. You are side 0 of a
  `Game` whose bot is `showdown.human.HumanBot`: it answers from the list of decisions you've made so far
  and raises `NeedDecision` when the list runs out. The page shows that request, appends your answer and
  replays the game from the same seed (about 10–30 ms per replay). `tests/test_human.py` guards the replay.
- **Teams:** ready-made lane builds from `showdown/presets.make_team(lane, seed)`.

## Build and publish

```bash
python scripts/build_web.py
```

That writes `web/engine.json` (the `showdown` package, the cube CSV and card power, committed) and fetches the
runtime into `web/pyodide/` (git-ignored). Artifacts can't serve `.zip`, so the standard library goes up as
`pyodide/stdlib.json` and the page rebuilds the zip in memory. `pyodide.js` and `pyodide.asm.js` load from
jsdelivr; the page's published files are:

| Published path | Source |
|---|---|
| `index.html` (the page) | `web/index.html` |
| `engine.json` | `web/engine.json` |
| `pyodide/pyodide.asm.wasm` | `web/pyodide/pyodide.asm.wasm` |
| `pyodide/stdlib.json` | `web/pyodide/stdlib.json` |
| `pyodide/pyodide-lock.json` | `web/pyodide/pyodide-lock.json` |

After changing engine code, re-run the build and republish so `engine.json` matches.
