# Research: Python Standards, Skills and Cleanup

Decisions behind [plan.md](plan.md). Each has a decision, a reason and the alternatives rejected. Facts come from the repository (read-only checks made while specifying) or from the local drafts; anything not yet confirmed is marked **Assumption** and is settled in the branch named.

## R-01: Version floor 3.13, development default 3.15

- **Decision**: `requires-python >=3.13`; classifiers 3.13, 3.14, 3.15; Ruff `target-version = "py313"` in the checked-in settings (set in 014-004, with the 4.2.0 amendment, because `ruff format` at `py314` or `py315` rewrites `except (A, B):` to the unparenthesized form; confirmed with Ruff 0.17.7); Pyrefly `python-version` passed per version on the command line; the development environment and the published-image default stay 3.15.
- **Reason**: the code uses only two forms that 3.13 rejects (`lazy` imports, unparenthesized `except A, B:`), so a floor of 3.13 widens the audience cheaply. Ruff formats for the target version, so the floor is the safest checked-in value.
- **Rejected**: floor 3.14 (excludes the stable release most users have); per-version Ruff settings files (drift).

## R-02: Interpreters in a git-ignored `python/` folder

- **Decision**: `uv python install 3.13 3.14 3.15 --install-dir python`, with `/python/` in `.gitignore`; one environment per version under that folder (never the working copy's `.venv`).
- **Reason**: the owner wants the interpreters inside the project, out of git, and reproducible by one command.
- **Interpreter selection**: `.python-version` (3.15) is tracked and stays; every local command and CI job selects the version explicitly (`UV_PYTHON=<V>` or `--python <V>` for `uv sync` and `uv run`) and starts with an assertion that `sys.version_info[:2]` equals `V`; the spike (T038) records the working form here.
- **Recorded commands**: the exact working commands found by the spike (T038) and the settings branch (T058) are written in this section; `contracts/version-check.md` refers to it until `PYTHON.md` states them in 014-016. 3.13 is not installed, so the install needs network access.
- **Assumption**: uv's `--install-dir` and the `UV_PYTHON_INSTALL_DIR` variable behave as documented for the installed uv; confirmed by the spike (014-003) before anything depends on it.
- **Rejected**: system-wide interpreters (not reproducible); a script that installs them (clarify answer: documented command only).

## R-03: The per-version check is a documented command

- **Decision**: `PYTHON.md` documents a short shell loop over the three versions that runs Ruff once at the checked-in target `py313`, and for each version asserts the interpreter, runs Pyrefly with `--python-version`, and pytest with the coverage folder of that version. The CI matrix is the gate. No file is added to `tools/`.
- **Reason**: clarify answer. A script would be new code under the strict tool rules (tests, a behavior file, 90% coverage) for a command typed rarely. The `.pre-commit-config.yaml` hooks run on the development version (3.15) only; the other versions are covered by the documented command and the CI matrix; the hooks file is reviewed in 014-007.
- **Rejected**: a `tools/` script with tests.

## R-04: CI matrix and coverage folders

- **Decision**: `.gitlab-ci.yml` runs `lint` and `test` once per version (images `python:3.13-bookworm`, `python:3.14-bookworm`, `python:3.15-bookworm`); `publish` runs once on 3.15. Each test job writes HTML, XML and data files to `coverage/py313`, `coverage/py314` or `coverage/py315` (the default `addopts` stay for a plain `uv run pytest`; the per-version command overrides `COVERAGE_FILE=coverage/py<V>/.coverage`, `--cov-report=html:coverage/py<V>/html` and `xml:coverage/py<V>/coverage.xml`; the spike confirms that a repeated `--cov-report` replaces the one in `addopts`); the pipeline's coverage badge reads the 3.15 job. The 90% gate is never lowered; a drop on one version from version-dependent branches is a finding to fix.
- **Reason**: separate folders stop runs overwriting each other (spec edge case); the registry file is built once.
- **Assumption**: the runner can pull the three images; the owner checks in branch 014-003 (T040) and the matrix is introduced in 014-007 only when the pipeline is green.
- **Rejected**: a single combined report (hides a per-version drop).

## R-05: Newer-syntax rewrite and the spike

- **Decision**: a spike on a scratch copy outside the tree (014-003) applies the mechanical rewrite, then runs Pyrefly and the full suite on 3.13 and 3.14 and records every real failure (for example an unquoted forward reference, pytest-bdd evaluating annotations, a 3.14 API). `lazy import x` becomes `import x` at the top of the module; `except A, B:` becomes `except (A, B):`. Where an annotation names an import that exists only under `TYPE_CHECKING`, the module starts with `from __future__ import annotations` (owner decision): every module that has a `TYPE_CHECKING` block gets it, today 18 files of `src/aoc_framework`, 0 of `tools/` and 132 test modules, enforced by a third rule of guard G-0, which also covers an annotation that names a name defined later (`site/submission.py:88`, a dataclass that annotates itself: without the future import it raises `NameError` on 3.13), so the count is 18 + 1. At target `py313` `ruff check .` reports 610 errors on the unrewritten tree (306 TC004, 220 syntax including the `except` forms, 78 RUF100, 6 F821), almost all in `tests/`; the interim exclusion in 014-004 to 014-006 bridges that, and the removal of `lazy` leaves 15 `I001` to fix. The spike records the Ruff `py313` rule changes this causes and checks the 8 internal `lazy from aoc_framework…` imports for import cycles when they become top-level imports. pytest-bdd step modules keep real imports. Note (unverified): PEP 758 may let 3.14 already accept `except A, B:`; the spike confirms which interpreters parse it. Until the tests tree is clean (014-006) 3.13 and 3.14 can only run a subset (a compile check, an import smoke test, pytest on files that parse), recorded in R-02.
- **Reason**: the spike turns unknowns into a list before any branch depends on them.
- **Assumption** (spec): the spike finds no dependency missing on 3.13 or 3.14; if it does, a branch is added before 014-004.
- **Rejected**: rewriting first and discovering failures branch by branch.

## R-06: Guard G-0 (newer syntax)

- **Decision**: a token scan finds a `lazy` keyword at the start of an import statement, and a parse-tree check finds an `except` clause that lists several exceptions without parentheses (by the tokens between `except` and the colon). The scan is per tree and grows with the branches: `src/aoc_framework` and `tools` in 014-004, `tests/aoc_framework` and `tests/tools` in 014-005, the rest of `tests/` in 014-006. `ast.parse(feature_version=(3, 13))` is only an extra check where it can reject a construct; the spike (014-003) confirms what it rejects. A third rule requires `from __future__ import annotations` in every module with a `TYPE_CHECKING` block (R-05).
- **Reason**: `feature_version` covers only some older constructs, so it cannot be the definition of "runs on 3.13"; the token scan is exact for the two known forms on every interpreter (measured on 3.15.2: `ast.parse(feature_version=(3, 13))` accepts `lazy` and rejects `except A, B:`, so the token scan is the primary check for `lazy`), and the 3.13 job of the CI matrix is the real proof that the whole tree runs there.
- **Proof**: a `lazy import` planted in a module of each tree is reported.
- **Rejected**: grep only (flags strings and comments).

## R-07: Guard G-1 (import sections) and Ruff

- **Decision**: the guard reads each module's tokens after the docstring and requires three comment lines (standard libraries, third-party packages, local application) in that order, each followed by its imports or `# None`. Ruff `I001` (isort) is kept on; whether `I001` and `ruff format` leave the commented sections alone is a spike item (014-003) covering the sections with `# None`, `from __future__`, `TYPE_CHECKING` blocks, function-level imports and modules with no imports; any conflict is recorded as a documented exception.
- **Reason**: the sections are a project convention that Ruff cannot check; the guard and the one-off insert script share one definition of "section", kept in one helper (DRY).
- **Assumption**: `ruff format` and `ruff check` leave the three comments in place; confirmed in 014-008 red first.
- **Rejected**: a guard without the insert script (about 330 files by hand).

## R-08: Guard G-2 (class layout)

- **Decision**: an AST guard over production code (`src/aoc_framework`, `tools`): a class with at least one custom method (dataclasses and exception classes included; a class with only fields or a docstring is skipped) must show the section comments of its non-empty groups in order (initialization, public methods, properties, private methods, dunder methods), members alphabetized within each, `@property` pairs together in the properties section. Test classes are exempt. The reorder script uses the same member classification as the guard.
- **Reason**: spec FR-006 and the owner's decisions.
- **Rejected**: applying it to tests (owner decision: production code only).

## R-09: Library logging and the guards L-1 to L-3

- **Decision**: `logger = logging.getLogger(__name__)` in each module that logs (7 `log = logging.getLogger(__name__)` lines today, plus `redaction.py:127`, which attaches a filter to aocd's loggers through a `getLogger` of another name; the owner decides in 014-011 how L-1 and L-2 treat it); `logging.getLogger("aoc_framework").addHandler(logging.NullHandler())` in `aoc_framework/__init__.py`; L-1 forbids `addHandler`, `setLevel`, `basicConfig`, `disable` and `FileHandler`/`StreamHandler` use in library code; L-2 requires the name `logger` from `getLogger(__name__)`; L-3 forbids a token argument or a token-named variable in a log call (and an f-string that formats one).
- **Reason**: a library never configures output; the application decides. Tokens never appear in logs (Principle IV).
- **Proof**: each guard fails on a planted violation; the NullHandler test asserts no "no handlers" warning and no output when nothing is configured (spec scenario 5).
- **Rejected**: handlers in the library "for convenience"; `warnings` instead of logging for runtime events (documented in `LOGGING.md` as the rule of when each is used).

## R-10: The 11 WARNING calls

- **Decision**: reviewed with the owner in 014-011, one question per call whose level might change; the levels and the reasons are recorded in one place, the section "WARNING levels" of `audit-baseline.md` (filled in 014-011); `LOGGING.md` states the rules and refers to that record; a changed level gets a test first.
- **Reason**: the spec defers the levels to the branch that touches the code (clarify, deferred list).
- **Rejected**: deciding levels from a distance now.

## R-11: Skills delivered together, one restart

- **Decision**: 014-001 copies `local/python-skill/` to `.claude/skills/python/`, replaces `.claude/skills/pytest/` with `local/pytest-skill/` (which carries `references/behavior-extraction.md`, `testing-practices.md`, `bdd.md` and `CHANGES.md`), removes `.claude/skills/extract-python-behavior/`, and in the same branch writes the plugin switches. Guards that name the old skill (`tests/infrastructure/test_behavior_files.py` at the lines that read the skill path and text, `tests/infrastructure/test_testing_standard.py` at the required name) change first, red, to the new location and the name `/pytest extract-behavior`; `PYTEST.md` and `CLAUDE.md` follow.
- **Reason**: skills, plugins and MCP servers load at start, so one batched change needs one restart; the old procedure and the new must not coexist.
- **Rejected**: promoting the skills in two branches (two restarts); keeping the old skill beside the new one (two procedures).

## R-12: Skill portability is checked by hand

- **Decision**: no guard (clarify answer). The skills contain no project term, and every `references/…` link resolves; this is checked by hand when the skills are copied in and again in the audits A1 and A2. The Ruff `extend-exclude` entry for `.claude/skills/pytest` stays or goes in 014-001 (the folder holds Markdown only, so it changes nothing).
- **Reason**: the skills change rarely; a guard is more code than the check is worth.
- **Rejected**: a portability guard in `tests/infrastructure`.

## R-13: Plugin settings

- **Decision**: in the tracked `.claude/settings.json`, `enabledPlugins` entries set to `false` for `ecc@ecc`, `gitlab@anthropic-plugin-directory`, `git-pr-workflows`, `feature-dev`, `unit-testing`, `developer-essentials`, `comprehensive-review`, `tui-master@claude-plugin-marketplace` (a project setting overrides user scope) and `python-development`; `true` for `modern-python`, `pr-review-toolkit`, `skill-creator`. `.claude/settings.local.json` is not touched. After the restart the lists are checked: skills `python` and `pytest` present, `extract-python-behavior` absent, no component of a disabled plugin, the MCP failure notices of `ecc` and `gitlab` gone, `modern-python`'s shim still answers a bare `python` call with the `uv` suggestion. `CLAUDE.md` names the enabled plugins and why.
- **Reason**: spec FR-015; the disabled plugins load hundreds of skills and agents this project never uses.
- **Rejected**: deleting plugins (not visible or reversible); `settings.local.json` (not shared).

## R-14: Removal of `src/aoc` and `src/utils`

- **Decision**: five tracked files go (`src/aoc/__init__.py`, `src/aoc/y2025/__init__.py`, `src/aoc/y2025/day_01.py`, `src/utils/__init__.py`, `src/utils/parsing.py`), with the `src/aoc` lines of `.gitignore`. Tests first: the guards that read the constitution's layout wording, the coverage scope, the three-situations check and the sample paths change red; then the removal and the text edits (`CLAUDE.md`, `README.md`, `PYTEST.md`, the constitution 4.1.0). Kept on purpose, (the "Removed-folder allow-list" of `data-model.md`, confirmed by the search in T028): the strings of `tests/tools/history_audit/**`, `tests/infrastructure/test_build_contents.py` (sdist forbidden list), `test_coverage_scope.py` (removed-folders list), `test_behavior_files.py` where it matches, `behavior/tools/history_audit.md`, `docs/user-acceptance-testing.md` (history of recipes, edited by the owner), the bare-name probes of `test_three_situations.py`, `FORBIDDEN_TOP_LEVEL` in `tests/aoc_framework/package/scanning.py`, the history-audit puzzle-path rule and its accepted entry in `tools/history_audit.toml`, the wheel-content check, the UAT recipes that plant `import utils`, and the earlier specifications as history.
- **Reason**: spec FR-016; removing early shrinks every later count.
- **Gate**: full suite, coverage unchanged, `uv build` contents unchanged, history audit exit 0, and a search for the two names finds only the kept items.
- **Rejected**: keeping the folders "for later" (they are placeholders); dropping the boundary guards (a solutions folder could return).

## R-15: Audits and remediation

- **Decision**: A0 (branch 000, read-only counts per tree), A1 (014-012, after the mechanical branches), A2 (014-016). Mechanical counts: `type: ignore`, `Any`, `except Exception` and bare `except`, `raise` in `except` without `from`, f-strings in log calls, `assert` in `src`, public callables without `Raises:`, mutable defaults, module-level side effects, `print` in library code, calls of `aoc_framework` not by keyword. Judgment checks come from the skills' checklists. A0 also counts, per tree, the modules with a `TYPE_CHECKING` block (future-import work) and the classes a G-2 definition selects. A1 audits against the local drafts `local/PYTHON-local.md` and `local/LOGGING-local.md` plus the skill checklists, because `PYTHON.md` and `LOGGING.md` do not exist yet; the findings still open after 014-015 (A2) are fixed inside 014-016 before its merge request. A finding is fixed unless the owner accepts it with a reason in the audit file (clarify answer). Remediation is one tree per branch, production before tests; a behavior-affecting fix is tests first with a recorded red step; a defect becomes a strict `xfail` test plus an issue and its own commit.
- **Reason**: spec FR-018 and FR-019.
- **Rejected**: a severity threshold; fixing during the audit.

## R-16: Release 0.6.0

- **Decision**: one MINOR release (`requires-python`, the package logger and its rename are package changes), made by `tools/release.py` in the close-out branch; afterwards the owner audits the history, pushes `main` and the tag to the mirror, runs the `publish` job, checks the install on 3.13, 3.14 and 3.15 in fresh environments, and attaches the registry files to the GitHub Release (`tools.release_files`). The change-log entry names the package changes and the repository-only changes.
- **Reason**: spec FR-020; the working agreements' release flow (section 7).
- **Rejected**: a PATCH release (the version floor changes what can be installed); one release per branch.

## R-17: Spec Kit sequence

- **Decision**: branch 000 runs specify, clarify, plan, checklist (it needs `plan.md`), tasks and analyze, each planned and approved separately. Later: `/speckit-constitution` for each amendment (4.1.0 in 014-002, 4.2.0 in 014-004, the structural-comment exception in 014-008, the Principle VI pointer in 014-016; its scope guard limits it to constitution content), `/speckit-implement` for one branch phase at a time, `/speckit-converge` at close-out.
- **Reason**: owner instruction that no Spec Kit step is skipped; the checklist skill's prerequisite script fails without `plan.md`.
- **Rejected**: running the checklist before the plan.
