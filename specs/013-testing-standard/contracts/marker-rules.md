# Contract: Marks and Options

## Marks

| Mark | Meaning | Place |
|------|---------|-------|
| `unit` | one unit in isolation | `unit/` under `tests/aoc_framework`, `tests/tools` |
| `integration` | real collaborating modules | `integration/` under the same trees |
| `bdd` | a Gherkin scenario | `tests/bdd/` (until the BDD move also the old module `bdd/` folders) |
| `infrastructure` | a guard of the repository | `tests/infrastructure/` |
| `slow` | over 5 seconds | anywhere, with its kind mark |
| `debug` | runs only on request | anywhere, with its kind mark |
| `flaky` | quarantined, with cause and date in the standard | anywhere, with its kind mark |

## The root rule (`tests/conftest.py`)

1. A test lives under a place that names a kind (`unit/`, `integration/`, `bdd/` under `tests/bdd`, or `tests/infrastructure/`); otherwise it fails with "test must live under …".
2. It carries exactly one kind mark and that mark equals the place's kind; otherwise it fails at setup with a message that names the folder and the mark found.
3. `bdd` is not allowed outside `tests/bdd/` once the move is done; `infrastructure` is not allowed outside `tests/infrastructure/`.
4. Stacking marks never replace the kind mark and are not counted as one.
5. An unregistered mark is an error (`--strict-markers`).

## Options

| Option | Effect |
|--------|--------|
| (none) | `debug` tests are skipped with the reason "use --run-debug" |
| `--run-debug` | `debug` tests also run |
| `--run-all` | everything runs, `debug` included |

`-m "not slow"`, `-m "not flaky"` and `-m flaky` use the marks directly.

## Checks

Tests in `tests/infra/unit/test_marker_rules.py` (later `tests/infrastructure/`): one case per rule above, each with a made-up path and mark set; one case for each option calling the plugin hook functions directly (no `pytester`). The existing functions `expected_test_type` and `marker_rule_violation` keep their names and signatures (keyword calls).
