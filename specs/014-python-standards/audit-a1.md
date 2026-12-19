# Audit A1: Python Standards, Skills and Cleanup

**Task**: T080 (branch 014-012). Read-only: no source, test, skill or document other than this file was changed. The owner's decisions (T081) are recorded in the last column once given.

**Audited**: 2026-12-14, branch `014-012-reaudit-a1`, commit `11b42f6` of `main` (the mechanical branches 004 to 011 are merged).

**Measured against**: the local drafts `local/PYTHON-local.md` and `local/LOGGING-local.md` (the documents do not exist yet) and the checklists of the two skills (`anti-patterns.md`, `style-and-types.md`, `errors-and-validation.md`, `logging-and-observability.md`, `design-and-structure.md` of the `python` skill; `testing-practices.md` and `bdd.md` of the `pytest` skill; `PYTEST.md`).

**Script**: `local/a0_audit.py` re-run unchanged (sha256 beginning `e1ee210a65a3cba6`, as at A0); scans of this audit are `local/a1_scan.py`, `local/a1_scan2.py` and `local/a1_scan_tests.py` (git-ignored, read-only). Collected tests: **3,131** (A0: 2,915).

## 1. Counts, A0 to A1

A cell shows `A0 → A1` where the value changed. A row that the script omits at zero is shown as 0.

| Rule | src/aoc_framework A0 → A1 | tools A0 → A1 | tests A0 → A1 |
|---|---|---|---|
| ... of which still lack it | 19 → 0 | 0 | 132 → 0 |
| Any import lines | 0 | 0 | 31 |
| Any references | 0 | 0 | 164 |
| WARNING calls | 11 | 0 | 0 |
| assert statements | 0 | 0 | 3600 → 3723 |
| broad except | 3 | 2 | 14 |
| classes with a method: dataclass | 3 | 0 | 8 |
| classes with a method: exception class | 37 | 0 | 0 |
| classes with a method: plain class | 18 | 2 | 37 |
| files | 36 | 5 | 293 → 301 |
| files with no imports at all | 1 | 0 | 2 |
| files with the future import (new row) | 19 | 0 | 138 |
| files with the three import-section comments (new row) | 35 | 5 | 299 |
| getLogger calls | 8 → 9 | 0 | 10 |
| lazy import lines | 22 → 0 | 5 → 0 | 178 → 0 |
| module-level call statements | 3 → 4 | 0 | 37 |
| modules naming a class defined at or after the annotation | 2 | 0 | 3 |
| modules needing the future import (union of both rules) | 19 | 0 | 132 → 138 |
| modules with a TYPE_CHECKING block | 18 | 0 | 132 → 138 |
| positional calls of aoc_framework names (heuristic) | 5 | 0 | 30 |
| public callables that raise without Raises: | 1 | 32 | 40 |
| raise in except without from | 0 | 0 | 0 |
| token-named variables in log calls | 0 | 0 | 1 |
| type: ignore comments | 2 | 0 | 26 |
| unparenthesized except clauses | 11 → 0 | 2 → 0 | 2 → 0 |

What the counts say: the syntax rules are met (no `lazy` import, no unparenthesized `except`), every module that needs the future import has it, every module that imports anything (339 of 339) carries the three import sections (the 3 modules with no imports at all, one in the package and two in the tests, have none), and the two rows that grew by one in `src/aoc_framework` (`getLogger calls`, `module-level call statements`) are the `NullHandler` line of `__init__.py`, added in 014-011 on purpose. The remaining nonzero rows are traced to findings in section 3, except the heuristic rows below.

Heuristic rows that give no finding: `positional calls of aoc_framework names` (5 in the package, 35 in all: the five are calls of aocd's own names, `Example`, `AocdError`, `get_soup`, `DeadTokenError` and `coerce`, and the project guard `tests/infrastructure/test_call_sites.py` is the authority and passes); `rule 3 forward or self annotation` (5 modules, all covered by the future import, which the guard G-0 requires); `token-named variables in log calls` in tests (1: a test of the masking, in code that guard L-3 does not scan by design).

## 2. How each rule was checked

| Source | Rule | Checked | By |
|---|---|---|---|
| `anti-patterns.md`, drafts §8 | broad or bare `except`; swallowed errors | production and tools | scan (`ExceptHandler` by type and body) and read |
| same | lost cause (`raise` without `from`) | all trees | count (0) |
| same | `assert` in production | production | count (0) |
| same | unclosed resources, no timeout | production, tools | scan (`open`, `os.open`, `urlopen`, `subprocess`) and read of every hit |
| same | import-time side effects, global mutable state | production | scan (module-level calls, `global`, module-level `dict`/`list`) and read |
| same | `print` and f-string messages in log calls; ERROR for expected conditions | production | scan (0 `print`, 0 f-string, no ERROR call) |
| `errors-and-validation.md`, drafts §8 | errors derive from `UserError`; `Raises:` documented | production | scan (class bases) and count |
| drafts §4 | `# type: ignore` with a reason; `Any` | all trees | `tokenize` scan |
| drafts §5 | Google docstrings, `__init__` with `Args:` | production | scan (`__init__` with parameters but no `Args:`) |
| drafts §9, `LOGGING.md` draft §2 | a justified `# noqa`; a library prints nothing | all trees | `tokenize` scan; scan of `sys.stderr` and `print` |
| `design-and-structure.md` | module and function size, god module | production, tools | scan (lines per module and function) and read of the largest |
| `logging` draft §4 and §6 | levels; `warnings` versus logging | production | WARNING review of 014-011 (`audit-baseline.md`); no `warnings.warn` exists |
| `testing-practices.md`, `bdd.md`, `PYTEST.md` | assertion in every test, no sleep, mocks at the boundary, no real network or home, one Act, loops, skips and `xfail` with reasons | tests | scan (`assert`, `raises`, helper names, `sleep`, `skip`, `xfail`, loops) and read of every flagged site; the style, marker and behavior guards already hold layout, docstrings and labels |
| `bdd.md` | scenarios free of implementation words | 35 feature files, 211 scenarios | word scan (1 hit) |
| FR-013 | the two skills have no project term and every link resolves | `.claude/skills/python`, `.claude/skills/pytest` | search for project names, tools, documents and feature numbers (0 hits) and a link and file check (42 references, 0 unresolved); the `python` skill states the override rule (`SKILL.md`, "Override rule"), the `pytest` skill states that a project's own standard overrides it |

Limits: the production modules (41 files) and the tools (5) were read where a scan flagged something and for the error-handling, resource and logging rules; the 301 test modules were scanned and read only where flagged, since the guards hold their layout, labels, docstrings and behavior files. A2 (014-016) repeats these scans unchanged.

## 3. Findings

Severity: **high** = a defect or a rule the guards do not hold that could change behavior; **medium** = a rule not met, without a behavior risk, or a design decision; **low** = wording, a missing reason or a docstring section. No finding is high.

| ID | Where | Rule (source) | Severity | Proposed action | Owner decision |
|---|---|---|---|---|---|
| A1-P01 | package: `cache/puzzle.py:429` (ARG002), `site/policy.py:54` and `:107` (PLC0415), `site/unlock.py:25` (PLC0415), `users/models.py:163` (B010) and `:222` (PLC0415), `users/paths.py:246` (B010) | a justified `# noqa` (drafts §9) | low | fix: add the reason to each of the 7 comments | Fix (014-013), owner 2026-12-14 |
| A1-P02 | package: `site/policy.py:73` `# type: ignore[override]` | a reason in the same comment (drafts §4) | low | fix: add the reason | Fix (014-013), owner 2026-12-14 |
| A1-P03 | package: `site/policy.py:63` (`IdentifiedHeaders.__init__`), `users/plain_browser.py:171` (`PlainFirefoxSession.__init__`) | an `__init__` has its own docstring with `Args:` (drafts §5) | low | fix: add `Args:` | Fix (014-013), owner 2026-12-14 |
| A1-P04 | package: `private_files.py:90` `write_private_atomic` | `Raises:` for what a public callable raises (`errors-and-validation.md`) | low | fix: add `Raises: OSError` (the bare re-raise of the caught error) | Fix (014-013), owner 2026-12-14 |
| A1-P05 | package: `users/acquire.py:184` and `:194`, `users/plain_browser.py:268` and `:296` write to `sys.stderr` | a library prints nothing (`LOGGING` draft §2; `anti-patterns.md`) | medium | accept: the text is the prompt of the explicit, interactive sign-in (never run from tests, CI or background code); record it as the one exception in `LOGGING.md` (014-016) | Accept, owner 2026-12-14: the interactive sign-in prompt; documented in LOGGING.md as the one exception (014-016) |
| A1-P06 | package: `users/_aocd.py:26`, `:39`, `:43`, `users/paths.py` `_configure_if_chosen` at import, `__init__.py:13` | import-time side effects (`anti-patterns.md`) | medium | accept: aocd must be configured before it is imported; the file carries the E402 marker the guard G-1 accepts and the module docstring says why; the NullHandler line is the library standard | Accept, owner 2026-12-14: aocd must be configured before import; the NullHandler line is the library standard |
| A1-P07 | package: `site/repair.py:181` (`except FileExistsError: continue`), `users/paths.py:351` (`except UserError: return`), `private_files.py:124` (`suppress(FileNotFoundError)`) | a swallowed error needs a reason in a comment (drafts §8) | low | fix: add a one-line reason at each | Fix (014-013), owner 2026-12-14 |
| A1-P08 | package: `site/settings.py:91` `_CACHE`, `users/paths.py:314` `global _CONFIGURED`, `users/redaction.py` `TOKEN_FILTER` | global mutable state (`anti-patterns.md`) | low | accept: each is the one process-wide record (lock-protected or idempotent), and the code says so | Accept, owner 2026-12-14: the reason given in the row |
| A1-P09 | package: `cache/puzzle.py:361`, `users/acquire.py:145`, `private_files.py:123` | broad `except` (`anti-patterns.md`) | low | accept: each has its reason in the comment (a parser may fail in any way; best-effort close; cleanup then bare re-raise) | Accept, owner 2026-12-14: the reason given in the row |
| A1-P10 | package: `cache/puzzle.py` 620 lines with a 22-method class and `submit_answer` 61 lines; `users/errors.py` 563 lines (24 classes); `users/acquire.py:250` `refresh_token` 62 lines; `site/submission.py:266` `decide_from_memory` 60 lines; `users/plain_browser.py:332` `plain_firefox_factory` 52 lines; `users/store.py:306` `record_verified` 51 lines | god module, long function (`design-and-structure.md`) | low | accept: cohesive, each function below the Ruff limits; a split would only move code | Accept, owner 2026-12-14: the reason given in the row; the three added sites and the corrected class count recorded 2026-12-19 |
| A1-P11 | package: `users/browser.py:30` `BrowserGoneError(Exception)` | errors derive from `UserError` (drafts §8) | low | accept: an internal signal between a driver session and `acquire`, caught there and never shown to a caller | Accept, owner 2026-12-14: the reason given in the row |
| A1-P12 | package: `site/repair.py` `raise AssertionError  # pragma: no cover` (end of the backup writer); `users/book.py:284` `raise AssertionError(plan)  # pragma: no cover` (end of `AccountBook._apply`: every plan kind is handled) | no `assert` for invariants; an explicit exception (drafts §8) | low | accept: unreachable by construction, marked as such | Accept, owner 2026-12-14: the reason given in the row; `users/book.py` site added 2026-12-19 |
| A1-T01 | tools: 32 public callables that raise without `Raises:` (`history_audit.py` 8, `registry_check.py` 1, `release.py` 9, `release_files.py` 9, `session_snapshot.py` 5) | `Raises:` (`errors-and-validation.md`) | low | fix: add the section in the tools remediation | Fix (014-014), owner 2026-12-14 |
| A1-T02 | tools: `release.py:346`, `release_files.py:264`, `session_snapshot.py:363` and `:400` run a child process without a `timeout` | no timeout (`anti-patterns.md`) | medium | fix: add a bounded `timeout` to each (the network calls already have one) | Fix (014-014), owner 2026-12-14: test first, then a bounded timeout |
| A1-T03 | tools: `registry_check.py:232`, `release_files.py:265` `# noqa: S607` | a justified `# noqa` (drafts §9) | low | fix: add the reason | Fix (014-014), owner 2026-12-14 |
| A1-T04 | tools: `history_audit.py` 1,002 lines, `session_snapshot.py` 740 lines | god module (`design-and-structure.md`) | low | accept: one script each with one purpose, standard library only (the layout rule of `tools/`) | Accept, owner 2026-12-14: the reason given in the row |
| A1-T05 | tools: `session_snapshot.py:375` and `:717` `except BaseException` | broad `except` (`anti-patterns.md`) | low | accept: terminate or remove the partial result, then bare re-raise | Accept, owner 2026-12-14: the reason given in the row |
| A1-X01 | tests: 226 of 311 `# noqa` comments carry no reason (SLF001 110, F403 48, B018 45, PLC0415 32, S603 28, others) | a justified `# noqa` (drafts §9) | medium | decide: (a) fix by adding a reason to each, or (b) move the self-explaining codes (SLF001: tests read private state; B018: a property read is the act; F403: star import of the step modules) to a documented per-file ignore for `tests/` in `pyproject.toml` and add reasons to the remaining ones. Proposed: (b) | Fix (014-015), owner 2026-12-14: option (b), a documented per-file ignore for SLF001, B018 and F403 plus a reason on the rest |
| A1-X02 | tests: 20 of 26 `# type: ignore` comments carry no reason (`test_settings_set.py`, `test_submission_pure.py`, `test_unlock.py` and 5 more) | a reason in the same comment (drafts §4) | low | fix: add the reason (mostly "a deliberately wrong argument") | Fix (014-015), owner 2026-12-14 |
| A1-X03 | tests: 31 tests with no visible `assert` (`refusal(...)`, `refused(...)` helpers and "must not raise" tests in `test_paths.py`, `test_release_run.py`, `test_check_available.py`, `test_submission_pure.py`) | every test asserts (`testing-practices.md` §9) | low | accept: the assertion is inside the named helper or is the absence of an exception, both labelled `# Act / Assert` | Accept, owner 2026-12-14: the reason given in the row |
| A1-X04 | tests: 163 loops inside tests (over documented sets of paths, years, errors; two-thread tests) | no logic in tests, use `parametrize` (`testing-practices.md` §2) | low | accept: each loop checks one outcome over a documented set; converting would multiply test ids without a clearer failure | Accept, owner 2026-12-14: the reason given in the row |
| A1-X05 | tests: `tests/bdd/003-site-interaction/too_soon.feature:3` says "waiting function" | scenarios free of implementation words (`bdd.md`) | low | fix: reword the description line | Fix (014-015), owner 2026-12-14 |
| A1-X06 | tests: 40 public test helpers raise without `Raises:` | `Raises:` | low | accept: not applicable to test helpers; the rule is for the library's callers | Accept, owner 2026-12-14: the reason given in the row |

Counts: 12 findings for the package, 5 for tools, 6 for tests (23 groups); by severity 0 high, 4 medium (A1-P05, A1-P06, A1-T02, A1-X01), 19 low. Findings the owner may want to split into single rows: A1-P01 (7 rows), A1-P07 (3), A1-T01 (32), A1-X01 (226), A1-X02 (20).

## 4. Rules that passed (no finding)

Newer syntax (guard G-0), the import sections (G-1) and the class layout (G-2) hold on all trees; the library logging rules (L-1 to L-3) hold; no `assert`, `print`, bare `except`, mutable default, `Any`, `raise` without `from` or f-string log message in production code; every WARNING call has its reviewed level; the two skills are portable (no project term, 42 references resolve, the override rule is stated).

## 5. Owner decisions

Decided on 2026-12-14, one question per rule and tree (the owner accepted every recommended action; no group was split, no finding was deferred, so no issue is opened).

| Tree | Rule | Findings | Decision | Branch |
|---|---|---|---|---|
| package | reasons on `# noqa` and `type: ignore`, `Args:`, `Raises:`, a reason on swallowed errors | A1-P01, P02, P03, P04, P07 | fix (14 sites) | 014-013 (T083) |
| package | a library prints nothing | A1-P05 | accept; `LOGGING.md` names the sign-in prompt as the one exception | 014-016 (T091) |
| package | import-time side effects | A1-P06 | accept | none |
| package | global state, broad `except`, module size, `BrowserGoneError`, unreachable `raise` | A1-P08 to P12 | accept (reasons in the rows) | none |
| tools | `Raises:`, reason on `# noqa: S607` | A1-T01, T03 | fix | 014-014 (T085) |
| tools | timeout on a child process | A1-T02 | fix; test first, recorded red | 014-014 (T085) |
| tools | module size, `BaseException` cleanup | A1-T04, T05 | accept | none |
| tests | `# noqa` without a reason | A1-X01 | fix by option (b): a documented per-file ignore for SLF001, B018 and F403 in `pyproject.toml`, a reason on the rest | 014-015 (T087) |
| tests | `type: ignore` reason; scenario wording | A1-X02, X05 | fix | 014-015 (T087) |
| tests | helper assertions, loops, `Raises:` on helpers | A1-X03, X04, X06 | accept | none |

Counts: 11 findings to fix (A1-P01 to P04 and P07, A1-T01 to T03, A1-X01, X02 and X05), 12 accepted, 0 deferred, 23 in all. The behavior-affecting fix is A1-T02; the rest change comments, docstrings, one feature-file line and one Ruff setting for the tests. The settings change of A1-X01 is a change to `pyproject.toml` made in branch 014-015 and is planned there.
