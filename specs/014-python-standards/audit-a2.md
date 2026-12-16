# Audit A2: Python Standards, Skills and Cleanup

**Task**: T094 (branch 014-017, `audit-a2`). Read-only until the owner's triage (section 5): no source, test, skill or document other than this file was changed to make the counts. Fixes decided at triage are separate commits of this branch.

**Audited**: 2026-12-15, branch `014-017-audit-a2`, commit `edf625f` of `main` (every branch of the feature up to the documents, 014-016, is merged; the close-out branches are not).

**Measured against**: the root documents `PYTHON.md` and `LOGGING.md` (in force since 014-016, constitution 4.3.0), `PYTEST.md`, and the checklists of the two skills (`anti-patterns.md`, `style-and-types.md`, `errors-and-validation.md`, `logging-and-observability.md`, `design-and-structure.md` of the `python` skill; `testing-practices.md` and `bdd.md` of the `pytest` skill). A1 used the local drafts of the two documents.

**Script**: `local/a0_audit.py` re-run unchanged (sha256 beginning `e1ee210a65a3cba6`, as at A0 and A1); the scans are `local/a1_scan.py`, `local/a1_scan2.py` and `local/a1_scan_tests.py` run unchanged, plus a `tokenize` check of every `# noqa`, `# type: ignore` and `# pyrefly: ignore` comment (git-ignored, read-only). Collected tests: **3,156** (A0: 2,915; A1: 3,131).

## 1. Counts, A0 to A1 to A2

A cell shows `A0 → A1 → A2` where the value changed and one value where it did not. A row that the script omits at zero is shown as 0.

| Rule | src/aoc_framework | tools | tests |
|---|---|---|---|
| files | 36 | 5 | 293 → 301 → 305 |
| Any import lines | 0 | 0 | 31 → 32 |
| Any references | 0 | 0 | 164 → 166 |
| WARNING calls | 11 | 0 | 0 |
| assert statements | 0 | 0 | 3600 → 3723 → 3752 |
| broad except | 3 | 2 | 14 |
| classes with a method: dataclass | 3 | 0 | 8 |
| classes with a method: exception class | 37 | 0 | 0 |
| classes with a method: plain class | 18 | 2 | 37 → 38 |
| files with no imports at all | 1 | 0 | 2 |
| files with the future import | 19 | 0 | 138 |
| files with the three import-section comments | 35 | 5 | 299 → 303 |
| getLogger calls | 8 → 9 | 0 | 10 |
| lazy import lines | 22 → 0 | 5 → 0 | 178 → 0 |
| module-level call statements | 3 → 4 | 0 | 37 |
| modules naming a class defined at or after the annotation | 2 | 0 | 3 |
| modules needing the future import (union of both rules) | 19 | 0 | 132 → 138 |
| modules with a TYPE_CHECKING block | 18 | 0 | 132 → 138 |
| positional calls of aoc_framework names (heuristic) | 5 | 0 | 30 |
| public callables that raise without Raises: | 1 → 0 | 32 → 0 | 40 |
| raise in except without from | 0 | 0 | 0 |
| token-named variables in log calls | 0 | 0 | 1 |
| type: ignore comments | 2 | 0 | 26 |
| unparenthesized except clauses | 11 → 0 | 2 → 0 | 2 → 0 |

What changed since A1, and why: the test tree gained four files, one class and 29 assertions from the branches 013 to 016 (the three timeout tests of 014-014, `RecordingTimer`, and `test_standard_documents.py`); all 303 modules that import anything carry the three import-section comments (305 files, 2 with no imports); the two `Raises:` rows are now 0 (A1-P04, A1-T01 fixed in 014-013 and 014-014). No row is worse than A1. The two rows that give no finding as at A1: `positional calls of aoc_framework names` (the same 35 sites: the five in the package are calls of aocd's own names; the test sites are the same helpers) and `broad except` (the same five sites, all accepted at A1, section 5).

## 2. How each rule was checked

| Source | Rule | Checked | By |
|---|---|---|---|
| `PYTHON.md` §6, §7 and §2 | syntax for 3.13, import sections, class layout | all trees | the guards G-0, G-1, G-2 (they pass) and the three-version gate |
| `PYTHON.md` §4, §9 | a reason in every `# noqa`, `# type: ignore`, `# pyrefly: ignore` | all trees | `tokenize` scan of the comment text (305 comments: 27 package, 15 tools, 263 tests) |
| `anti-patterns.md`, `PYTHON.md` §8 | broad or swallowed `except`; lost cause; `assert` in production | production and tools | `a1_scan.py` and `a1_scan2.py` (same sites as A1) and read |
| same | unclosed resources, no timeout | production and tools | scan (`open`, `os.open`, `urlopen`, `subprocess`) and read: every external call has a timeout; `session_snapshot.stream_git` has the timer of A1-T02 |
| same | import-time side effects, global state | production | scan (module-level calls, `global`): the same four module-level calls and one `global` as A1 (A1-P06 and A1-P08, accepted) |
| `LOGGING.md` §2, §4, §5 | one `logger`, no root-logger call, arguments not f-strings, levels, no token | production and tools | guards L-1 to L-3 and the scans; the 11 WARNING calls against `audit-baseline.md` (same lines); `print` 0; `sys.stderr` writes only at the four documented sign-in lines (`acquire.py`, `plain_browser.py`) |
| `PYTHON.md` §5, `errors-and-validation.md` | Google docstrings, `__init__` with `Args:`, `Raises:` | production and tools | scan (0 callables without `Raises:`; every `__init__` with parameters has `Args:`) |
| `design-and-structure.md` | module and function size | production and tools | scan; the largest are the same as at A1 (accepted) |
| `testing-practices.md`, `bdd.md`, `PYTEST.md` | assertion in every test, no sleep, mocks at the boundary, one Act, loops, skips with reasons | tests | `a1_scan_tests.py` and read of each flagged site: 32 tests without a visible `assert` (the A1-X03 helpers), 163 loops (A1-X04), 1 `sleep`, 1 skip with a reason, 1 test with several Acts |
| `bdd.md` | scenarios free of implementation words | 35 feature files | word scan: 0 hits (A1-X05 fixed) |
| FR-013 | the two skills have no project term and every link resolves | `.claude/skills/python`, `.claude/skills/pytest` | by hand: a search for project and tool names, document names (`PYTEST.md`, `CLAUDE.md`, `PYTHON.md`, `LOGGING.md`), feature numbers and "constitution" finds 0 hits (the words "solution" and "resolution" occur in unrelated sentences); a link and file check; the `python` skill still states the override rule |
| `PYTHON.md`, `LOGGING.md`, `CLAUDE.md` | quoted paths, commands and tables are true | the three documents | the guard `test_standard_documents.py` (paths, enforcers); by hand: the Ruff ignores of §5 (`D203`, `D213` in `pyproject.toml`), the four sign-in lines, and the flag `--no-bin` of `uv python install` (named in `PYTHON.md` §2; `uv python install --help` confirms it, but research R-02 recorded it as not yet exercised) |
| `behavior/` | the `Source:` line ranges point to the code they cite | 313 `Source:` lines, 304 line ranges | scan against the definition lines of the named callable |

Limits: the production modules (41 files) and the tools (5) were read where a scan flagged something and for the error-handling, resource and logging rules; the 305 test modules were scanned and read only where flagged, since the guards hold their layout, labels, docstrings and behavior files.

## 3. Findings

Severity: **high** = a defect or a rule the guards do not hold that could change behavior; **medium** = a rule not met, without a behavior risk, or a design decision; **low** = wording, a missing reason or a docstring section.

| ID | Where | Rule (source) | Severity | Proposed action | Owner decision |
|---|---|---|---|---|---|
| A2-D01 | `behavior/`: of 193 `Source:` ranges that name a callable, 154 differ from its definition lines (many by one line), and 9 ranges end beyond the end of their file (for example `private_files.md` cites `private_files.py:39-50` for a function at 38 to 49); already so on `main` before the feature | a `Source:` reference gives `file:line` of the code (`behavior-extraction.md`) | low | fix: a one-off script rewrites each range to the callable's definition lines (decorators included), followed by a check that reports 0 mismatches; ranges that name no callable are listed and checked by hand | Fix (014-017, commit B), owner 2026-12-15 |
| A2-X01 | tests: 11 `# pyrefly: ignore[...]` comments without a reason (`test_sharing.py:50` and `:56`, `test_publish.py:36`, `:176`, `:185`, `test_refresh.py:40`, `test_aocd_guard.py:144`, `test_unlock_guard.py:53`, `test_submit_too_soon.py:40`, `test_isolation.py:83`, `tests/support/steps/submission.py:141`) | a `# pyrefly: ignore` needs a reason in the same comment (`PYTHON.md` §4); A1 counted `# type: ignore` only | low | fix: add the reason to each (read from the line: a fake in place of the real type, a deliberately wrong argument) | Fix (014-017, commit C), owner 2026-12-15 |
| A2-X02 | tests: `tests/tools/session_snapshot/unit/test_stream_git.py:213` `time.sleep(0.05)` | no sleep in a test (`PYTEST.md`) | low | accept: it polls, bounded by a deadline, for a real child process to end (`os.kill(pid, 0)`); time-machine cannot fake a process | Accept, owner 2026-12-15: the reason given in the row |
| A2-D02 | `PYTHON.md` §2 names `uv python install --no-bin`, which research R-02 recorded as not exercised | a document states only what was checked | low | accept: `uv python install --help` lists the flag as "Do not install a Python executable into the `bin` directory", which is what the sentence says; owner chose to exercise it | Fix, done: exercised on 2026-12-15, see section 5 |

Counts: 4 findings (0 high, 0 medium, 4 low); owner decisions: 3 fix (A2-D01, A2-X01, A2-D02), 1 accept (A2-X02), 0 deferred. The 12 findings accepted at A1 are unchanged (the same sites, section 2) and are not re-opened; the 11 findings fixed at A1 were re-checked by the scans (0 `noqa` or `type: ignore` without a reason, 0 missing `Raises:`, 0 `__init__` without `Args:`, the timeouts present).

## 4. Rules that passed (no finding)

Newer syntax (G-0), the import sections (G-1), the class layout (G-2) and the library logging rules (L-1 to L-3) hold on all trees and on all three versions; no `assert` in production, no `print` or f-string log message, no bare `except`, mutable default, `Any` or `raise` without `from`; every external call has a timeout; the WARNING levels agree with `audit-baseline.md`; the scenarios are free of implementation words; the two skills hold no project term and every reference resolves; `PYTHON.md` and `LOGGING.md` quote only paths, commands and rules that exist.

## 5. Owner decisions

Decided on 2026-12-15, one question per finding (the owner took the recommended action for A2-D01, A2-X01 and A2-X02; for A2-D02 the owner chose to exercise the command instead of accepting). No finding was deferred, so no issue is opened.

| Tree | Finding | Decision | Branch and commit |
|---|---|---|---|
| behavior files | A2-D01 `Source:` ranges | fix: resync by script, post-check 0 mismatches | 014-017, commit B (8821ffa) |
| tests | A2-X01 11 `# pyrefly: ignore` without a reason | fix: add the reasons | 014-017, commit C (94a15f2) |
| tests | A2-X02 `time.sleep(0.05)` bounded poll of a real child process | accept (reason in the row) | none |
| documents | A2-D02 `uv python install --no-bin` | fix by exercising it: `uv python install 3.13 --install-dir <scratch> --no-bin` installed 3.13.18 into the scratch folder, the interpreter ran (`3.13.18`), and `~/.local/bin` held only `python3.15` before and after, so no link was added; the sentence in `PYTHON.md` is true as written | done in this commit, no document change |

Counts: 3 findings fixed or verified (A2-D01 and A2-X01 by commits of this branch, A2-D02 by the check above), 1 accepted, 0 open. SC-005 holds: after commits B and C the A0 script gives the same counts as in section 1, a scan of all 305 `# noqa`, `# type: ignore` and `# pyrefly: ignore` comments finds none without a reason, and all 314 `Source:` ranges lie inside their files and name the definition they cite (the script reports 0 changes on a second run; the error classes of `errors.py` and the event types of `history_audit.py` were set by hand).

## 6. Collected tests per branch

Method: for each merge commit of the feature on `main`, `pytest --collect-only -q` with the 3.15 interpreter in a separate worktree (outside the repository folder, removed afterwards); the sorted test ids of consecutive commits are compared. Each row: before, added (ids that appear), removed (ids that vanish), after; before plus added minus removed equals after for every row. The feature starts at 2,915 tests (`330ca01`).

| Branch | Merge commit | Before | Added | Removed | After |
|---|---|---|---|---|---|
| 014-000 python-standards | 91e8f7d | 2,915 | 0 | 0 | 2,915 |
| 014-001 skills-and-plugins | 8966921 | 2,915 | 2 | 0 | 2,917 |
| 014-002 remove-solutions | 0f9eebf | 2,917 | 5 | 1 | 2,921 |
| 014-003 interpreters-spike | 96e1d8a | 2,921 | 2 | 1 | 2,922 |
| 014-004 syntax-package | 1c6b02f | 2,922 | 44 | 0 | 2,966 |
| 014-005 syntax-tests-a | b5e4f74 | 2,966 | 6 | 0 | 2,972 |
| 014-006 syntax-tests-b | 1674952 | 2,972 | 4 | 7 | 2,969 |
| 014-007 version-settings | 4a89d98 | 2,969 | 13 | 1 | 2,981 |
| 014-008 import-sections-package | 46ba896 | 2,981 | 41 | 0 | 3,022 |
| 014-009 import-sections-tests | 0805cdb | 3,022 | 4 | 0 | 3,026 |
| 014-010 class-layout | 4c5f633 | 3,026 | 48 | 0 | 3,074 |
| 014-011 logging | 11b42f6 | 3,074 | 57 | 0 | 3,131 |
| 014-012 reaudit-a1 | 4a8ae11 | 3,131 | 0 | 0 | 3,131 |
| 014-013 remediate-package | 1da29fc | 3,131 | 0 | 0 | 3,131 |
| 014-014 remediate-tools | 6842d42 | 3,131 | 6 | 0 | 3,137 |
| 014-015 remediate-tests | ae2ae77 | 3,137 | 1 | 0 | 3,138 |
| 014-016 documents | edf625f | 3,138 | 18 | 0 | 3,156 |
| 014-017 audit-a2 | c421f62 | 3,156 | 0 | 0 | 3,156 |
| 014-019 release-lock | 0360dc8 | 3,156 | 12 | 4 | 3,164 |
| 014-018 close-out | 611ea93 | 3,164 | 0 | 0 | 3,164 |
| 014-020 record-close-out | (this branch) | 3,164 | 0 | 0 | 3,164 |

The 14 removed ids are all accounted for (none is a lost test):

- 014-002: `test_constitution.py::test_problems_a_missing_required_phrase_is_reported[VIII-...]` for the removed `src/aoc` and `src/utils` phrase, replaced by the id of the new phrase (`[I-exactly one package]`).
- 014-003 and 014-007: `test_ci_publish_job.py` has one test that the manual jobs are the expected ones; it was renamed in 014-003 (`test_only_the_publish_and_image_check_jobs_are_manual`, because the spike added an image-check job) and renamed back in 014-007 (`test_only_the_publish_jobs_are_manual`, when that job was removed): one id removed and one added in each branch.
- 014-006: seven parametrised ids of `test_newer_syntax.py::test_a_planted_violation_in_each_tree_is_reported` for the two narrower test trees, replaced by the ids for the whole `tests` tree (`[except-tests]`, `[future-tests]`, `[lazy-tests]`) when the guard grew to scan all of `tests/`.
- 014-019: four ids of `tools/release` tests renamed because the lock step is now a check (`test_a_failing_lock_step_restores_every_file`, `test_a_lock_step_that_changed_the_lock_file_before_failing_is_restored`, `test_a_failing_uv_lock_is_reported_with_its_last_line` and `test_a_hanging_uv_lock_is_reported_as_timed_out`, the last also moved from `test_run_lock_timeout.py` to `test_check_lock_timeout.py`); the four new ids are the same tests under their new names. The other eight added ids are new tests: the lock-line edit (three spellings and four refusals) and the applied release that changes one line and only checks the lock.

Branches 014-017 to 014-020 were counted the same way at their merge commits `c421f62`, `0360dc8` and `611ea93` (014-020 is this record branch, which changes only documents and adds no test). 014-017 changes behavior-file lines and comments only (3,156 on each of 3.13, 3.14 and 3.15, also on its own branch after the fixes). 014-019 is the release-tool fix (T107): 3,164 on each of 3.13, 3.14 and 3.15 with 100% coverage. 014-018 is the release commit and adds no test. The feature ends at 3,164 tests (from 2,915): 249 more, the sum of the "Added" column minus the sum of the "Removed" column.

## 7. Release 0.6.0 record (T101)

What happened, from the output of the steps; the owner approved each command that changes something outside the working tree. Dates are UTC.

| Step | Result |
|---|---|
| Release applied (`tools.release --apply`, branch 014-018) | The first attempt failed on `uv lock --offline` ("Packages were unavailable because the network was disabled") and restored every file; the cause and fix are task T107 (branch 014-019, !92). The second attempt wrote four files; `uv.lock` changed in one line. |
| History audit before the tag | Status 0 on `611ea9323592`: 388 commits, 0 findings, 102 accepted occurrences, 0 stale entries. An earlier staged audit had exited 1 on `main`: `src/aoc/y2025/day_01.py` was accepted with 2 occurrences and its deletion is the third; the limit became 3 (commit `2c4cae3`, reviewed by the owner). |
| Tag | Lightweight tag `v0.6.0` on `611ea9323592`, pushed to `origin`; the audit again: status 0 on the same commit. |
| Mirror push (`github`, never forced) | `main` `63713d7` to `611ea93`; tag `v0.6.0` new. `git ls-remote` shows `main` and the tag equal on both remotes. |
| Pipelines | #269 (`main`, `lint` and `test` on 3.13, 3.14, 3.15) success; #270 (tag `v0.6.0`) success. |
| `publish` job 1217 (manual) | Succeeded: the registry check found 0.6.0 absent; the wheel (103.2 KiB) and the sdist (93.4 KiB) were uploaded. The registry lists 0.3.0, 0.4.0, 0.5.0, 0.5.1, 0.6.0. |
| Install check | The README "Installing" command with `advent-of-code-framework==0.6.0`, in a fresh environment outside the repository on 3.13, 3.14 and 3.15: each imported `aoc_framework` 0.6.0 from `site-packages`. |
| GitHub Release files | `uv run python -m tools.release_files prepare` (the two files match the registry index), then `gh release create v0.6.0 --verify-tag` with the change-log entry as notes; `tools.release_files verify` reported that the release holds the two registry files. |
| Second start of `publish` (it must fail at the registry check) | **Not done** (owner decision). Nothing is recorded as passed. |
| M18 (this record) | The owner chose a final audit and an approved mirror push of the last `main` commit after its merge; recorded when done. |
