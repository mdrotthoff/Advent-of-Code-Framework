# Quickstart: Checking the Testing Standard

Commands to prove each phase. Run from the repository root. Nothing here needs the network or a token.

## Always (every branch)

```text
ruff format --check .
ruff check .
pyrefly check
uv run pytest
uv run python -m tools.history_audit --staged --message FILE
```

Expect: clean output; the suite green with at least 90% coverage; the audit with 0 findings.

## Phase A: the standard

- `PYTEST.md` exists at the root and `CLAUDE.md` names it.
- `uv run pytest tests/repository -q` (later `-m infrastructure`): the constitution test requires 3.4.0 and the document test requires the reference.

## Phase B: guards

- `uv run pytest -m "not slow"`, `-m flaky`, `--run-debug`, `--run-all`: each runs as described in [contracts/marker-rules.md](contracts/marker-rules.md).
- Mutation: copy a test into a wrong folder or give it two kind marks; the root rule fails it. Remove a docstring or a label from a compliant file; the style guard names it.
- `tests/aoc` and `tests/utils` do not exist; `pytest --cov-report=term` lists only `src/aoc_framework` and `tools`.

## Phase C: layout

- `find tests -name '*.feature' | wc -l` gives 35, all under `tests/bdd/`; `find tests/aoc_framework -type d -name bdd` gives nothing.
- `uv run pytest --collect-only -m bdd -q | tail -1` gives the same scenario count as before the move.
- `uv run pytest -m infrastructure -q` runs the 181 guards.
- Mutation: put `import aoc` in a BDD test file; the boundary guard fails.

## Phase D: retrofit

- After each package branch: its legacy entries and Ruff ignore line are gone; `ruff check .` is clean; the collected count of the package is unchanged.
- At the end: `legacy_style.toml` is empty (and then deleted) and no blanket ignore of `ANN`, `D102`, `D103` remains.

## Phase E: behavior files

- `ls behavior/src/aoc_framework behavior/tools` shows one file per in-scope module; remove one and the guard names the module.

## Phase F: close-out

- No `legacy_*` file and no Transition table remain; the three mutations above still fail the right guard; the owner runs `uv run python -m tools.history_audit` (status 0); the mirror push is made by hand after the owner approves.
