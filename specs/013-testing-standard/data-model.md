# Data Model: The Testing Standard

The things this feature creates, changes or checks. Nothing here is code; each entity is a file, a mark, a rule or a unit of delivery.

## Test file

| Field | Rule |
|-------|------|
| Place | One of `tests/aoc_framework/<package>/<module>/{unit,integration}/`, `tests/tools/<module>/{unit,integration}/`, `tests/bdd/<NNN-slug>/`, `tests/infrastructure/` |
| Kind mark | Exactly one of `unit`, `integration`, `bdd`, `infrastructure`, matching the place |
| Stacking marks | Any of `slow`, `debug`, `flaky` |
| Style status | Compliant, or listed in the style legacy list until its branch merges |
| Name | `test_<module>.py`; BDD `test_<topic>_bdd.py`; guards `test_<what-it-guards>.py` |

State: **legacy** (listed) → **compliant** (entry removed by the retrofit branch of its package). A file never moves back.

## Test function

Has a name `test_<callable>_<condition>_<expected>` (not machine-checked), a docstring, the labels `# Arrange`, `# Act` (or `# Act / Assert`) and `# Assert`, and annotations (`-> None`, typed parameters). A BDD step function (decorated `given`, `when`, `then`) is not a test function: docstring and annotations only (the guard checks the docstring, Ruff the annotations). `# Arrange` may be absent only when `# Act` (or `# Act / Assert`) is the first comment of the body.

## Marks

| Mark | Kind or stacking | Allowed place | Notes |
|------|------------------|---------------|-------|
| `unit` | kind | `unit/` subfolders under `tests/aoc_framework`, `tests/tools` | |
| `integration` | kind | `integration/` subfolders under the same trees | |
| `bdd` | kind | `tests/bdd/` only (also the old module `bdd/` folders until the move) | |
| `infrastructure` | kind | `tests/infrastructure/` only | |
| `slow` | stacking | anywhere | takes over 5 seconds; not machine-enforced |
| `debug` | stacking | anywhere | skipped unless `--run-debug` or `--run-all` |
| `flaky` | stacking | anywhere | quarantine; listed in the standard with cause and date; the list starts empty |

## Legacy lists

Two TOML files under `tests/infrastructure/`; both can only shrink and are deleted at close-out.

| List | Entry | Removed by |
|------|-------|-----------|
| `legacy_style.toml` | `maximum` (recorded count, must equal the number of entries), then per entry `path` (test file), `reason`, `branch` (the retrofit branch that removes it; BDD files: the BDD retrofit branch) | the retrofit branch of the package |
| `legacy_behavior.toml` | `maximum` (equal to the entry count), then per entry `module` (in-scope source path), `reason`, `branch` | the behavior branch of the package |

Guard rules for both: an unlisted violation fails; a listed entry that already complies fails ("remove it"); an entry whose path no longer exists fails; a count different from `maximum` fails (both lists), so a new entry is a visible edit of two lines in review. Files created after the guard exists must comply from the start. Until the folder merge the files live under `tests/infra/`.

## Ruff ratchet

One `per-file-ignores` line per package, listing `ANN`, `D101`, `D102`, `D103`; the lines are complete only when `ruff check .` gives exactly the result it gives today (residual rule), so they also cover `tests/aoc_framework/conftest.py` (retrofit owner: the shared-support branch) and any helper folder that fails. A transitional `tests/bdd/**` line covers the moved BDD files and is deleted by the BDD retrofit branch. The line of a package is deleted by the retrofit branch of that package. At close-out no ignore of these rules remains for tests. `INP001`, `S101`, `S105`, `S106`, `PLR2004` and `FBT` stay for tests as justified ignores.

## Spec folder

`tests/bdd/<NNN-slug>/` where `<NNN-slug>` is the name of `specs/<NNN-slug>/`. It holds `<topic>.feature` and `test_<topic>_bdd.py` pairs. The mapping of the 35 files is in [contracts/test-layout.md](contracts/test-layout.md). Only specifications that have scenarios get a folder (001 to 006). Each folder has its own `conftest.py` that registers the shared steps and fixtures it needs. Today there are 29 tracked `bdd/` folders.

## Shared support module

Two kinds. **Fixture modules** `tests/support/<module>.py` (fixtures, fake drivers, doubles, the BDD `Scene` object, `isolation.py` with the autouse isolation fixtures) define `__all__` and are registered by import in each conftest. **Step modules** `tests/support/steps/<module>.py` define **no** `__all__` and are registered by a star import in the conftest of each spec folder that needs them (pytest-bdd does not find a step re-exported by name or `__all__`). Never copied; documented and annotated from creation.

## Behavior file

| Field | Rule |
|-------|------|
| Path | `behavior/<source path without .py>.md`, for example `behavior/src/aoc_framework/users/naming.md`, `behavior/tools/release.md` |
| Source | One in-scope module: 32 modules and 4 non-empty `__init__.py` of `src/aoc_framework`, 5 modules of `tools/` (41) |
| Content | Per public callable a table, one row per case: condition, inputs, exact result or error, other observable effects, **tests** (names of the tests that cover the row, or a strict `xfail` with its issue), note |
| Writer | The tracked skill `extract-python-behavior`; writes only under `behavior/`, never deletes |
| State | missing (listed) → written → reviewed; a `NEEDS REVIEW` note is never removed silently |
| Link to tests | Every row has at least one test; a row without a test becomes a test, written first |

## Branch (unit of delivery)

Name `013-NNN-<name>` (created by `/gl-branch`), one merge request, scope and dependencies as in [plan.md](plan.md). State: planned → in progress → merged (owner) → synced (`/gl-sync`). Branches are never deleted.

## Transition status table

A table in `PYTEST.md`: rule, enforced by (branch), state. Rows are removed as the branch that enforces them merges; the table itself is deleted at close-out.

## Counts the plan relies on

| Item | Count |
|------|-------|
| Function definitions | 1,536 today: 1,528 in scope (users 554, tools 303, site 217, cache 215, infrastructure 181 in `repository` and `infra`, private_files 28, package 26, _about 4) and 8 in the four example test files that are removed |
| Feature files / scenarios | 35 / 211 (001: 41, 002: 43, 003: 62, 004: 50, 005: 8, 006: 7) |
| In-scope modules | 41 |
| Branches | 23 (`013-000` to `013-022`) |
| Collected items | 2,742 in all today (BDD 227 collected for 211 scenarios; infrastructure 279 collected for 181 definitions) |

A count always names its unit: collected items (`pytest --collect-only -q`) for before and after comparisons, function definitions only for sizing. The counts are re-taken when each branch is planned.
