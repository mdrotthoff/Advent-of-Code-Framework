# Research: Self-Contained and Installable Framework

Decisions for the design. Each has Decision, Rationale and Alternatives considered. Nothing is left unresolved; the owner may veto any decision when the plan is reviewed. Facts come from read-only checks on 2026-11-26.

## R-01 Build backend

- **Decision**: `uv_build`, the backend that ships with the pinned uv (0.13.7). `[build-system] requires = ["uv_build>=0.13.7,<0.14"]`, `build-backend = "uv_build"`; `[tool.uv.build-backend] module-name = "aoc_framework"`, `module-root = "src"`, so the wheel and the source distribution contain only that module plus the metadata and the licence; `source-exclude` keeps `tests/`, `specs/`, `docs/`, `coverage/`, `local/` and `aoc-data/` out of the source distribution. `[tool.uv] package = false` is removed, so `uv sync` installs the framework as an editable package (importable without `PYTHONPATH`); `pythonpath = ["src"]` stays in the pytest settings for `aoc` and `utils`.
- **Rationale**: no extra tool to pin (constitution Principle II), a one-line module selection, pure Python package. The dependency `uv-build` (the PyPI name of the backend `uv_build`) is also added to the **dev** dependency group so the build can run offline with `--no-build-isolation` in the automated tests (no network, constitution Principle VIII). It is not one of the global tools Principle II forbids as project dependencies (Ruff, Pyrefly, pre-commit, `specify`).
- **Alternatives**: Hatchling and setuptools (a new build dependency and more configuration for the same result); keeping `package = false` and a separate hand-made archive (not "installable").

## R-02 The project file (FR-026)

- **Decision**: the single `pyproject.toml` becomes the framework's: `name = "advent-of-code-framework"`, a static `version` (a copy of the package's, R-03), `description`, `requires-python = ">=3.15"`, `dependencies = ["advent-of-code-data>=2.2.0", "aocd-example-parser>=2025.12.12", "urllib3>=2"]` (FR-025), `license = "MIT"`, `license-files = ["LICENSE"]`, **no `readme`**. The dev group and every tool table (pytest, coverage, ruff, pyrefly) stay. The pytest marker text "(src/framework only)" becomes "(src/aoc_framework only)". `uv lock` is run after the change (the lock entry changes from the virtual project `advent-of-code` to the editable package `advent-of-code-framework`).
- **Rationale**: one project file was the owner's decision; the repository `README.md` describes solutions and tooling, so it is not shipped as the package description until publishing is decided; `urllib3` is imported directly by the framework, so it is declared rather than relied on through aocd.
- **Alternatives**: a second project file as a workspace member (rejected by the owner); `readme = "README.md"` (would ship repository-specific text).

## R-03 Identity and version (FR-012 to FR-015, FR-017)

- **Decision**: a new private module `src/aoc_framework/_about.py` holds `NAME = "advent-of-code-framework"` and `VERSION`; `aoc_framework/__init__.py` exposes `__version__` (imported from `_about`, nothing else imported, so the package import stays cheap and creates nothing). `aoc_framework.site.identity` stops reading any file: `project_identity()` returns `(NAME, VERSION)` after the existing `SAFE_TOKEN` check; `ProjectIdentityError` is kept but now only for an unsafe value (its `path` field becomes `source`, the name of the place the value came from); the `root` parameter of `project_identity()` and `user_agent()` is removed. The identification text is `advent-of-code-framework/<version>` plus ` (<contact>)` exactly as before.
- **First version `0.2.0`**: this feature renames the import name and changes the identification text, which is a breaking change; while the major number is 0, a MINOR bump may break and a PATCH is a fix. The bump is made in the merge request of the change that needs it (a task in `tasks.md`); git tags `vX.Y.Z` on `main` after the merge are optional and, like branches, never deleted; there is no `CHANGELOG.md` (the specs and merge requests are the record). The rule is written in `docs/working-agreements.md`, not in the constitution.
- **Guard**: one test compares `_about.VERSION`, `[project].version` of the project file and the `advent-of-code-framework` entry of `uv.lock` (SC-006).
- **Rationale**: a source copy has no project file and no installed metadata, so the package must carry its own identity (clarification Q1/Q2); a constant in a private module is the simplest thing that works in all three situations.
- **Alternatives**: reading `importlib.metadata` with a project-file fallback (does not work for a bare source copy); one version only in the project file with a generated module (a source copy then has no version); a dynamic version read by the build backend (two moving parts for one number).

## R-04 Data folder (FR-018, FR-019)

- **Decision**: `resolve_data_dir(*, data_dir=None)` resolves in this order: (1) the explicit argument; (2) the environment variable `AOC_FRAMEWORK_DATA_DIR`; (3) `aoc-data/` beside the project file **when the source is a checkout**, meaning the package folder is `<root>/src/aoc_framework` and `<root>/pyproject.toml` exists (new `find_checkout_root()`); (4) otherwise the new `DataFolderNotFoundError`, which names the argument and the variable and creates nothing. `data_dir()` (which honours `AOCD_DIR` once `configure_aocd` has set it) and `configure_aocd` are unchanged. `find_project_root` (nearest ancestor project file) is removed.
- **Why narrower than FR-018's "above the source"**: an installed copy inside some other project's virtual environment would otherwise find that project's `pyproject.toml` and silently use its `aoc-data/` (and so would a source copy dropped inside any project). The checkout layout test is stricter and exact; FR-018's order and error are unchanged.
- **Rationale**: a dedicated variable name is explicit and cannot capture aocd's other installations (see R-14).
- **Alternatives**: reusing `AOCD_DIR` (see R-14); an ambient per-user folder such as `~/.local/share` (a default location is a default user in disguise; the rules say no).

## R-05 Boundary guards (FR-001 to FR-007, FR-025)

- **Decision**: a scanner built on the standard `ast` module, in `tests/aoc_framework/package/`. It reads every module under `src/aoc_framework` without importing it and examines: every `import` and `from ... import` at any depth (top level, inside functions, under `if TYPE_CHECKING`); relative imports (the level must not climb above the package); calls to `importlib.import_module` and `__import__` (allowed only at the listed call site `site/__init__.py`, and its target table values must start with `aoc_framework.`); string constants equal to `pyproject.toml` (allowed only in the listed module). The same scanner checks `tests/aoc_framework` (imports only `aoc_framework`, the standard library, the installed test tools; never `aoc` or `utils`). Failure messages name file, line and rule (FR-007).
- **Allow-lists in one typed file**, `tests/aoc_framework/package/allowlists.py`: third-party imports (`aocd`, `urllib3`), permitted outside reads (`pyproject.toml` in `users/paths.py`), the dynamic-import site, and the documented test exceptions (files that spawn a fresh process or copy the project file). A test compares the third-party list with the distribution's declared dependencies from the project file through a small mapping of distribution name to import name (`advent-of-code-data` to `aocd`, `urllib3` to `urllib3`; `aocd-example-parser` is declared but never imported). The README gets a short "Framework boundary" section pointing to that file as the one documented place (FR-021, SC-009).
- **Red is shown by mutation, not by failing the real tree** (the real tree passes today): the scanner is unit-tested on temporary trees with at least eight planted violations (SC-001), and a scratch mutation driver (as in feature 004) plants violations in a copy of the real tree.
- **Alternatives**: `ruff` banned-import rules (cannot see dynamic imports, string reads or the test tree uniformly, and do not give the allow-list one home); `import-linter` (a new tool for a three-package repository).

## R-06 Three situations (FR-008, SC-002, SC-004)

- **Decision**: one shared scenario script (kept as a test helper module so all three runs execute identical code) that prints: the package name and version, `__version__`, the identification text with an empty contact, the resolved data folder with `AOC_FRAMEWORK_DATA_DIR` set to a temp folder, and `list_users()` of the empty temp folder. It runs: (a) in the checkout (the existing suite plus the scenario); (b) as a **source copy**: `src/aoc_framework` copied alone to a temp folder with no project file, run with `PYTHONPATH` set to that folder (not `python -I`, which ignores `PYTHONPATH`); (c) **installed**: the wheel is built offline (`uv build --wheel --no-build-isolation --out-dir <tmp>`), its file list is checked (only `aoc_framework/` and the `*.dist-info` folder with the licence), and it is unpacked into a temp site folder used as the import path (a pure-Python wheel, once installed, is exactly its unpacked contents); third-party libraries come from the test environment. The three outputs must be equal.
- **Owner acceptance** covers what automated tests must not do: a real `uv pip install` of the wheel into a throwaway virtual environment outside the repository (network allowed there only to fetch dependencies).
- **Alternatives**: building and installing in tests with network access (forbidden by Principle VIII); skipping the installed case (the owner asked for both ways of use).

## R-07 Licence (FR-016)

- **Decision**: `LICENSE` at the repository root with the standard MIT text and the line `Copyright (c) 2026 David Rotthoff`; `license = "MIT"` and `license-files = ["LICENSE"]` in the project file; a licence line in the README stating that it covers this repository's own code only and that puzzle text and inputs are never committed or redistributed. The text is shown to the owner for approval when written. The history audit for a public remote stays with TODO-011.

## R-08 Typing marker

- **Decision**: an empty `src/aoc_framework/py.typed` file so type checkers treat the installed package as typed (constitution Principle III); the backend includes it with the module.

## R-09 The rename (FR-024, SC-010; first implementation slice)

- **Decision**: `git mv src/framework src/aoc_framework` and `git mv tests/framework tests/aoc_framework` (history kept), then one scripted rewrite over tracked text files of **code-form references only**: `from framework`, `import framework`, `framework.users|site|cache|private_files` (strings, patch targets, the lazy-export table in `site/__init__.py`, logger and prose references), `src/framework`, `tests/framework`, `BDD_ROOT = "framework"` in `tests/conftest.py`, and the pytest marker text. The plain word "framework" in prose is untouched. Then `ruff format` (the longer name re-wraps some lines; strings that stay too long are fixed by hand), clean `__pycache__` and stale `.pyc` files, run the whole suite, `ruff`, `pyrefly`. Historical records keep the old name with a short note: `docs/user-acceptance-testing.md` (Runs 1 to 5) and the specifications of features 001 to 004. The memory notes outside the repository are updated by hand.
- **Rationale**: a mechanical, reviewable change with the full suite as the safety net; done first so every later slice is written against the final name.
- **Alternatives**: a compatibility alias or shim module `framework` (rejected: never published, no outside users); renaming by hand file by file (error-prone).

## R-10 CI and tooling

- **Decision**: `.gitlab-ci.yml` keeps its shape; `uv sync --locked` now also installs the editable framework and `uv-build`. No separate CI job for `uv build` (the integration test of R-06 covers the build). Pre-commit hooks are unchanged.

## R-11 Documents (FR-021)

- **Decision**: README (what the package is, build, install from a wheel, source-copy use, the data-folder variable, the licence line, the "Framework boundary" section; commands lose `PYTHONPATH=src` where the editable install makes it unnecessary); `CLAUDE.md` (Layout, Tooling, Multi-user lines, "not an installable package" removed); `docs/working-agreements.md` (the version and bump rule of R-03); version strings and the identification text in the README and the acceptance record follow FR-017 (`advent-of-code-framework/0.2.0 (...)`).

## R-12 Acceptance Run 6 (owner)

- **Decision**: Bash with `python -c` (the lesson of Run 5); UAT-59 build and inspect the wheel and the source distribution, install the wheel into a throwaway virtual environment outside the repository and run the scenario there; UAT-60 source copy (copy `src/aoc_framework` to a temp folder, run the scenario with `PYTHONPATH`); UAT-61 data folder by variable, and the error with none (nothing created); UAT-62 the identification text is the same string in all three situations; UAT-63 no token anywhere, modes, leftovers and git. Results are recorded only from the owner's reports.

## R-13 Order of the implementation slices

- **Decision**: S0 rename; S1 identity and version; S2 data folder; S3 packaging; S4 boundary guards (needs S3 for the declared-dependency check) and the mutation run; S5 the three-situation scenario tests; S6 documents and the Run 6 cases; S7 quality gates. Then the owner's Run 6, the results commit, the merge request and the close-out. (Details in `plan.md` and, later, `tasks.md`.)

## R-14 Why not reuse `AOCD_DIR` for the owner's override

- **Decision**: the user-facing override is `AOC_FRAMEWORK_DATA_DIR`; `AOCD_DIR` keeps its existing role as the process-wide value that `configure_aocd` sets for aocd itself.
- **Rationale**: owners often set `AOCD_DIR` for a separate aocd installation; honouring it as this framework's override would silently put tokens and caches in the wrong place, which the multi-user rules (every operation names its account, no ambient state) forbid in spirit.
