# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

**One-time setup** (from `c:\dev\math-sdk\`):
```powershell
venv\Scripts\pip.exe install -e .
```

**Run a game** (must run from SDK root, not from inside the game folder):
```powershell
venv\Scripts\python.exe games\firstGame\run.py
```

**Run tests:**
```powershell
venv\Scripts\python.exe -m pytest tests\
```

**Run a single test file:**
```powershell
venv\Scripts\python.exe -m pytest tests\test_something.py
```

> The Makefile targets (`make run GAME=firstGame`, `make test`) use `env\` as the venv directory. The actual venv on this machine is `venv\`. Use the `venv\Scripts\python.exe` commands above instead.

## Architecture

This is a Python simulation engine for casino slot games. It generates books (simulation results), lookup tables, and configuration files for the RGS (Remote Gaming Server).

### SDK vs Game code

The repo has two layers:
- **SDK** (`src/`, `utils/`, `optimization_program/`) — shared engine, never modified per game
- **Game** (`games/<game_name>/`) — game-specific logic, one folder per game

Games import from the SDK. All imports like `from src.x import Y` and `from utils.x import Y` resolve relative to the SDK root (`c:\dev\math-sdk\`), which is why `run.py` must always be executed from there.

### Inheritance chain (bottom → top)

```
GeneralGameState          (src/state/state.py)          — simulation loop, book/library mgmt
  └─ Conditions           (src/state/state_conditions.py) — betmode/distribution state logic
       └─ Executables     (src/executables/executables.py) — reusable game actions (fs trigger, wincap, tumble)
            └─ GameCalculations  (game_calculations.py)   — game-level stub, extend here for custom math
                 └─ GameExecutables (game_executables.py) — calls SDK calculation modules (Lines, Scatter, etc.)
                      └─ GameStateOverride (game_override.py) — overrides reset/repeat/special-symbol logic
                           └─ GameState   (gamestate.py)  — defines run_spin() and run_freespin()
```

When writing game logic, `game_executables.py` is where win evaluation lives (calls `Lines`, `Scatter`, etc. from `src/calculations/`). `game_override.py` is where per-spin state resets and special symbol behaviour (e.g. multipliers on wilds) are customised.

### Key concepts

**`GameConfig`** (`game_config.py`) — singleton; defines all static game parameters: paytable, paylines, reel strips, special symbols, freespin triggers, and bet modes with their distributions. Inherits from `src/config/config.py`.

**`BetMode`** — a wagering mode (e.g. `base`, `bonus`). Has a cost multiplier, RTP target, wincap, and a list of `Distribution` objects.

**`Distribution`** — a simulation bucket within a BetMode. Each has a `criteria` name, a `quota` (fraction of sims), and `conditions` (dict controlling reel weights, multiplier values, whether freegame is forced, etc.).

**`run_spin()`** — called once per simulation number. Draws the board, evaluates wins, checks for freespin trigger, calls `run_freespin()` if triggered, then imprints the final win.

**`create_books()`** (`src/state/run_sims.py`) — the main simulation runner. Distributes `num_sims` across distributions according to their quotas, runs them (optionally multithreaded), then writes output files.

### Output files (under `games/<game_id>/library/`)

| Folder | Contents |
|---|---|
| `books/` | Simulation results as JSON/JSONL (`books_base.json`, `books_bonus.json`) |
| `lookup_tables/` | Win probability tables (`lookUpTable_base.csv`, etc.) |
| `forces/` | Force-play records and `force.json` for QA |
| `configs/` | `config.json` (BE), `config_fe_*.json` (FE), `math_config.json` (optimiser) |
| `publish_files/` | Compressed/optimised files ready for RGS upload |

### run.py flags

In `run.py`, the `run_conditions` dict controls what executes:
- `run_sims` — run simulations and write books/lookup tables (the main step)
- `run_optimization` — run the Rust optimisation algorithm (requires Cargo)
- `run_analysis` — generate analytics spreadsheet
- `run_format_checks` — run RGS verification checks

`num_sim_args` controls how many simulations per mode (`base`, `bonus`, etc.).
