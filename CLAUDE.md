# CLAUDE.md

Advent of Code solutions workspace. Not an installable package and not a CLI.
Remote: `git@gitlab.rotthoff.home:advent-of-code/advent-of-code.git`.

## Git workflow
- `main` is protected. Never commit or push to it; all changes reach `main` through merge/pull requests.
- Branch names: `<feature#>-<NNN>-<descriptive-name>`.
  - Work before any feature starts is feature `000`.
  - `NNN` increments for each branch created within or after a feature (`000-001-…`, `000-002-…`).
  - A branch that develops a feature itself always uses `NNN` = `000` (e.g. `001-000-multi-user-support`).
- Commit, push, and open merge requests only when asked.

## Layout
- `src/aoc/` – puzzle solutions (`yYYYY/day_NN.py`, each with `part1(data)` / `part2(data)`) and common solution code.
- `src/framework/` – local enhancements to aocd (`users`, `cache`, `site`). Extend aocd here; never modify the upstream package.
- `src/utils/` – shared local helper modules used to solve puzzles.
- `tests/` – mirrors `src/` (`tests/aoc`, `tests/framework`, `tests/utils`).
- `aoc-data/` – gitignored runtime data (per-user tokens, cached pages, inputs), at the project root.

## Tooling
- Python 3.15 managed by uv: `uv sync`, `uv run pytest`.
- Ruff (primary lint/format/type-annotation checks) and Pyrefly (secondary type checker) are used from the global install: `ruff check .`, `ruff format .`, `pyrefly check`. Same for `pre-commit` and `specify` (Spec Kit, skills `/speckit-*`). Do not add them as project dependencies.
- Imports resolve through `pythonpath = ["src"]` (e.g. `from utils.parsing import parse_ints`).
- Code is fully type-annotated (Ruff `ANN`). Tests use sample or made-up data only.

## Rules
- Never commit tokens, `.env` files, puzzle text, or puzzle inputs (Advent of Code asks that puzzle text and inputs not be redistributed). `.env` is gitignored.
- Multiple Advent of Code users are a core requirement: tokens, inputs, and caches are per user.
- Automation against adventofcode.com must cache responses, throttle requests, and send a descriptive User-Agent.
