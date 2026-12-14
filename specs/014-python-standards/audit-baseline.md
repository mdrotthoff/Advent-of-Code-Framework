# Baseline Audit A0: Python Standards, Skills and Cleanup

**Task**: T009 (branch 014-000). Read-only: no source, test or document was changed to make these counts.

**Measured**: 2026-12-13, branch `014-000-python-standards`, from commit `330ca01` of `main` (the feature folder is untracked).

**Tools**: Python 3.15.2, uv 0.13.15, Ruff 0.17.7, Pyrefly 1.5.3.

**Trees**: `src/aoc_framework`, `tools`, `tests`. `src/aoc` and `src/utils` (5 tracked files) are not counted: branch 014-002 removes them.

**Script**: `local/a0_audit.py` (git-ignored, standard library only, writes nothing). sha256 beginning `e1ee210a65a3cba6` (the full value is not written here because the history audit treats 64 hex digits as token-like text; recompute it with `sha256sum local/a0_audit.py`). A1 and A2 rerun it unchanged with `uv run python local/a0_audit.py`; the owner keeps a copy outside the working tree. A row that is absent from the table is 0 in every tree.

## Count table

Unit of every row: the item named (lines, clauses, modules, files, calls, classes). "Files" counts `.py` files.

| Rule | src/aoc_framework | tools | tests |
|---|---|---|---|
| files | 36 | 5 | 293 |
| ... of which still lack it | 19 | 0 | 132 |
| Any import lines | 0 | 0 | 31 |
| Any references | 0 | 0 | 164 |
| WARNING calls | 11 | 0 | 0 |
| assert statements | 0 | 0 | 3600 |
| broad except | 3 | 2 | 14 |
| classes with a method: dataclass | 3 | 0 | 8 |
| classes with a method: exception class | 37 | 0 | 0 |
| classes with a method: plain class | 18 | 2 | 37 |
| files with no imports at all | 1 | 0 | 2 |
| getLogger calls | 8 | 0 | 10 |
| lazy import lines | 22 | 5 | 178 |
| module-level call statements | 3 | 0 | 37 |
| modules naming a class defined at or after the annotation | 2 | 0 | 3 |
| modules needing the future import (union of both rules) | 19 | 0 | 132 |
| modules with a TYPE_CHECKING block | 18 | 0 | 132 |
| positional calls of aoc_framework names (heuristic) | 5 | 0 | 30 |
| public callables that raise without Raises: | 1 | 32 | 40 |
| raise in except without from | 0 | 0 | 0 |
| token-named variables in log calls | 0 | 0 | 1 |
| type: ignore comments | 2 | 0 | 26 |
| unparenthesized except clauses | 11 | 2 | 2 |

Collected tests: **2,915** (`uv run pytest --collect-only -q --no-cov -p no:cacheprovider | tail -1`).

## Command record

| Count | How it is measured (script function; independent check where exact) |
|---|---|
| lazy import lines | `ast`: `Import` or `ImportFrom` nodes with `is_lazy` set (3.15 parser); grep `^\s*lazy (import\|from)` agrees: 22 / 5 / 178 |
| unparenthesized except clauses | `ast`: `ExceptHandler` whose type is a `Tuple` and whose source character at `col_offset` is not `(`; a regex finds 12 single-line hits in the package and misses a clause that spans lines |
| broad except | handler with no type, or `Exception` or `BaseException` (alone or in a tuple) |
| modules with a TYPE_CHECKING block | an `if TYPE_CHECKING:` (or `typing.TYPE_CHECKING`) node anywhere in the module |
| modules naming a class defined at or after the annotation | function-signature annotations and module- or class-level `AnnAssign` whose names include a class of the same module whose last line is at or after the annotation's line |
| modules needing the future import | union of the two rows above; "still lack it" counts those without `from __future__ import annotations` |
| type: ignore comments | `tokenize` comment tokens matching `type:\s*ignore` |
| Any references / Any import lines | `ast` `Name` or `Attribute` named `Any`; `ImportFrom` aliases named `Any` (grep `\bAny\b` also hits prose) |
| print calls | `ast` `Call` of `print` |
| raise in except without from | `raise X` with no `from` inside an except body (not in nested definitions) |
| f-strings in log calls, token-named variables in log calls | calls `<log\|logger\|LOGGER\|logging>.<debug..critical\|exception\|log>(...)`; argument is a `JoinedStr`, or contains a name matching `token\|session\|cookie\|secret\|password` (case-insensitive) except names ending `_count`, `_file`, `_path` |
| getLogger calls | `ast` calls of an attribute named `getLogger` |
| WARNING calls | log calls with method `warning` in `src/aoc_framework` and `tools` (listed below) |
| assert statements | `ast.Assert` (the audit rule concerns `src`: 0 in the package) |
| public callables that raise without Raises: | public function or method with a direct `raise` and no `Raises:` in its docstring |
| mutable defaults | list, dict or set literal or constructor as a default argument |
| module-level call statements | module-body expression statements that are calls |
| positional calls of aoc_framework names (heuristic) | calls with positional arguments of a name imported from `aoc_framework` (or its module alias); the project guard `tests/infrastructure/test_call_sites.py` is the authority and passes, so these are heuristic hits to review in A1 (for example `Example(...)`, `get_soup(...)`, exception constructors from aocd that are re-exported) |
| classes with a method | `ClassDef` with at least one function in its body (the G-2 definition), split into dataclass (decorator `dataclass`), exception class (a base named `*Error`, `*Exception` or `*Warning`) and plain class; test classes in `tests` are counted but not selected by G-2 |
| import sections | `tokenize` comments equal to the three section comments, in order; files with no imports at all; files whose only imports are inside functions |

## Reconciliation with the plan's Scale/Scope estimate

| Figure | Plan said | Measured | Note |
|---|---|---|---|
| files (package / tools / tests) | 36 / 5 / 293 | 36 / 5 / 293 | agrees |
| lazy lines | 22 / 5 / 178 | 22 / 5 / 178 | agrees |
| modules needing the future import, package | 19 | 19 | 18 with a `TYPE_CHECKING` block plus `site/submission.py`; `users/errors.py` also trips the second rule but already has a block |
| `TYPE_CHECKING` modules in tests | 133 | 132 | the plan counted a grep for the word; `tests/aoc_framework/package/unit/test_boundary_scanner.py` only names it in text |
| unparenthesized except | 11 + 2 (+2 in tests) | 11 / 2 / 2 | agrees |
| broad except | 3 / 2 / 16 | 3 / 2 / 14 | the plan's 16 is a grep that also matches text inside fixture strings |
| type: ignore | 2 / 0 / 26 | 2 / 0 / 26 | agrees |
| Any | 2 / 0 / 195 | 0 refs, 0 imports / 0 / 164 refs + 31 imports | the plan's 2 in the package are prose ("Any other key", "Any failure"); tests 164 + 31 = 195 |
| print | 28 in tests | 0 calls | the 28 are `print(` lines inside a source string of `test_three_situations.py`; no real call |
| log = getLogger lines | 7 plus `redaction.py:127` | 8 getLogger calls in the package | agrees |
| WARNING calls | 11 | 11 | listed below |
| collected tests | 2,915 | 2,915 | agrees |

Corrected after the owner's approval: the plan's Scale/Scope (tests: 132 `TYPE_CHECKING` modules, 14 broad `except`, 164 `Any` references plus 31 imports, 0 `print` calls), research R-05 and `tasks.md` T039 (132 test modules).

## Judgment-check method (applied at A1 and A2, not here)

- Production code against `local/python-skill/references/` (`anti-patterns.md`, `style-and-types.md`, `errors-and-validation.md`, `logging-and-observability.md`, `design-and-structure.md`) and, once they exist, `PYTHON.md` and `LOGGING.md` (A1 uses `local/PYTHON-local.md` and `local/LOGGING-local.md`).
- Tests against `local/pytest-skill/references/testing-practices.md` and `bdd.md` and `PYTEST.md`.
- A finding is a table row: file, rule, severity, proposed action, owner decision (fix, accept with reason, defer with an issue). Counts above are rerun first; the judgment checks follow per tree, production before tests.
- The portability of the two skills (no project term, resolvable links) is checked by hand.

## WARNING calls (11) and their levels

Reviewed with the owner in branch 014-011 (T077); the lines are those after that branch. The owner decided the two calls that might have changed one by one; the other nine fall back to a default or ignore unusable user data, which an application should be able to see. No level changed, so no level test was added.

| Call | Level decided | Reason |
|---|---|---|
| `src/aoc_framework/cache/examples.py:98` | WARNING | A shared example file is damaged and ignored. |
| `src/aoc_framework/cache/puzzle.py:342` | WARNING (owner) | A damaged cache file is deleted so that aocd fetches it again: unexpected, and the program removes a file. |
| `src/aoc_framework/cache/puzzle.py:362` | WARNING (owner) | The example finder failed and the caller silently gets no examples; a broken parser is worth seeing. |
| `src/aoc_framework/site/settings.py:138` | WARNING | An unusable `request_gap` or similar number setting; the default is used. |
| `src/aoc_framework/site/settings.py:154` | WARNING | An unusable `contact_email`; the default is used. |
| `src/aoc_framework/site/settings.py:169` | WARNING | `config.json` is damaged; the defaults are used. |
| `src/aoc_framework/site/settings.py:191` | WARNING | `config.json` is unreadable; the defaults are used. |
| `src/aoc_framework/site/settings.py:206` | WARNING | `config.json` could not be created; the defaults are used. |
| `src/aoc_framework/site/settings.py:224` | WARNING | The account file is damaged; the defaults are used. |
| `src/aoc_framework/site/settings.py:236` | WARNING | An account's `wait_limit` is unusable; the default is used. |
| `src/aoc_framework/users/accounts.py:285` | WARNING | The single accounts file could not be created from the old files; the old files are used as they are. |

## Lists behind the counts

### unparenthesized except (15)

- `src/aoc_framework/cache/examples.py:89`
- `src/aoc_framework/site/repair.py:112`
- `src/aoc_framework/site/settings.py:184`
- `src/aoc_framework/site/settings.py:197`
- `src/aoc_framework/site/settings.py:302`
- `src/aoc_framework/users/accounts.py:173`
- `src/aoc_framework/users/accounts.py:198`
- `src/aoc_framework/users/paths.py:101`
- `src/aoc_framework/users/paths.py:155`
- `src/aoc_framework/users/plain_browser.py:85`
- `src/aoc_framework/users/registry.py:225`
- `tests/aoc_framework/surface.py:50`
- `tests/infrastructure/test_no_keyword_only.py:172`
- `tools/registry_check.py:238`
- `tools/release.py:434`

### WARNING calls (11)

- `src/aoc_framework/cache/examples.py:92`
- `src/aoc_framework/cache/puzzle.py:400`
- `src/aoc_framework/cache/puzzle.py:538`
- `src/aoc_framework/site/settings.py:132`
- `src/aoc_framework/site/settings.py:148`
- `src/aoc_framework/site/settings.py:163`
- `src/aoc_framework/site/settings.py:185`
- `src/aoc_framework/site/settings.py:198`
- `src/aoc_framework/site/settings.py:216`
- `src/aoc_framework/site/settings.py:226`
- `src/aoc_framework/users/accounts.py:220`

### token-named log arg (1)

- `tests/aoc_framework/users/errors/integration/test_errors_masking.py:34`

### rule 3 forward or self annotation (5)

- `src/aoc_framework/site/submission.py`
- `src/aoc_framework/users/errors.py`
- `tests/aoc_framework/users/plain_browser/unit/test_plain_session_lifecycle.py`
- `tests/aoc_framework/users/plain_browser/unit/test_sqlite_timeout.py`
- `tests/support/data_folder.py`

### positional calls of aoc_framework names (35)

- `src/aoc_framework/cache/examples.py:167`
- `src/aoc_framework/cache/puzzle.py:243`
- `src/aoc_framework/cache/puzzle.py:246`
- `src/aoc_framework/cache/puzzle.py:452`
- `src/aoc_framework/site/submission.py:132`
- `tests/aoc_framework/cache/examples/integration/test_sharing.py:101`
- `tests/aoc_framework/cache/examples/integration/test_sharing.py:141`
- `tests/aoc_framework/cache/examples/integration/test_sharing.py:153`
- `tests/aoc_framework/cache/examples/integration/test_sharing.py:192`
- `tests/aoc_framework/cache/examples/integration/test_sharing.py:71`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:161`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:162`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:163`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:164`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:193`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:194`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:195`
- `tests/aoc_framework/cache/examples/unit/test_examples.py:196`
- `tests/aoc_framework/cache/puzzle/integration/test_isolation.py:106`
- `tests/aoc_framework/cache/puzzle/integration/test_isolation.py:152`
- `tests/aoc_framework/cache/puzzle/unit/test_get_prose.py:248`
- `tests/aoc_framework/cache/puzzle/unit/test_get_prose.py:270`
- `tests/aoc_framework/cache/puzzle/unit/test_get_prose.py:291`
- `tests/aoc_framework/cache/puzzle/unit/test_refresh.py:185`
- `tests/aoc_framework/cache/puzzle/unit/test_refresh.py:186`
- `tests/aoc_framework/cache/puzzle/unit/test_refresh.py:219`
- `tests/aoc_framework/cache/puzzle/unit/test_refresh.py:275`
- `tests/aoc_framework/site/identity/integration/test_identity_real_project.py:60`
- `tests/aoc_framework/site/policy/integration/test_requests_in_use.py:203`
- `tests/aoc_framework/site/policy/integration/test_requests_in_use.py:55`
- `tests/aoc_framework/site/policy/integration/test_requests_in_use.py:90`
- `tests/aoc_framework/site/submission/integration/test_replies_from_site.py:41`
- `tests/bdd/002-page-caching/test_shared_items_bdd.py:136`
- `tests/bdd/002-page-caching/test_shared_items_bdd.py:227`
- `tests/support/steps/site.py:48`
