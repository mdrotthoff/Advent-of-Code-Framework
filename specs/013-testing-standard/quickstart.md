# Quickstart: Checking the Testing Standard

Commands to prove each phase. Run from the repository root. Nothing here needs the network or a token.

## Always (every branch)

```text
ruff format --check .
ruff check .
pyrefly check
uvx ruff@0.17.6 check . && uvx ruff@0.17.6 format --check .
uvx pyrefly@1.5.2 check --python-interpreter-path .venv/bin/python
uv run pytest
uv run python -m tools.history_audit --staged --message FILE
```

Expect: clean output; the suite green with at least 90% coverage; the audit with 0 findings.

## Phase A: the standard

- `PYTEST.md` exists at the root and `CLAUDE.md` names it.
- `uv run pytest --no-cov tests/repository -q` (later `-m infrastructure`; a partial run needs `--no-cov`): the constitution test requires 4.0.0 and the document test requires the reference.

## Phase B: guards

- `uv run pytest --no-cov -m "not slow"`, `-m flaky` (no tests yet: exit status 5), `--run-debug`, `--run-all`: each runs as described in [contracts/marker-rules.md](contracts/marker-rules.md).
- Mutation: copy a test into a wrong folder or give it two kind marks; the root rule fails it. Remove a docstring or a label from a compliant file; the style guard names it.
- `tests/aoc` and `tests/utils` do not exist; `pytest --cov-report=term` lists only `src/aoc_framework` and `tools`.

## Phase C: layout

- `find tests -name '*.feature' | wc -l` gives 35, all under `tests/bdd/`; `find tests/aoc_framework -type d -name bdd` gives nothing.
- `uv run pytest --collect-only -m bdd -q | tail -1` gives the same collected count (227) as before the move; the move changes no count.
- `uv run pytest --no-cov -m infrastructure -q` runs the guards (181 definitions, 279 collected today, plus the guards this feature adds).
- Mutations: put `import aoc` in a BDD test file and in a `tests/support` module; the boundary guard fails each time. Remove one autouse registration from `tests/bdd`; the isolation guard fails. Rename a moved step; a scenario fails with a step-not-found error.

- Checkpoint: after the BDD move merges, the owner runs `uv run python -m tools.history_audit` (status 0) before the retrofit starts.

## Phase D: retrofit

- After each package branch: its legacy entries and Ruff ignore line are gone; `ruff check .` is clean; the collected count of the package is unchanged; the AST no-assertion-changed proof (FR-032) reports every test identical.
- At the end: `legacy_style.toml` is empty (and then deleted) and no blanket ignore of `ANN`, `D101`, `D102`, `D103` remains.

## Phase E: behavior files

- `ls behavior/src/aoc_framework behavior/tools` shows one file per in-scope module; remove one and the guard names the module.

## Phase F: close-out

- No `legacy_*` file and no Transition table remain; the seven mutations (wrong mark, wrong folder, missing docstring, missing label, missing annotation, missing behavior file, forbidden import in a BDD file) each fail the right guard; the constitution's transitional clause is deleted; the owner runs `uv run python -m tools.history_audit` (status 0); the mirror push is made by hand after the owner approves (preconditions: fetch, `main` equals `origin/main`, audited HEAD); branch `013-023-record-close-out` then records the owner-only steps.
