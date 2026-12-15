# CLAUDE.md

The constitution (`.specify/memory/constitution.md`) governs; this file is runtime guidance only.

Advent of Code solutions workspace. The framework package `aoc_framework` is an installable distribution (`advent-of-code-framework`, built with `uv build`); there is no CLI. Puzzle solutions live in their own repository and use the published package.
Remote: `git@gitlab.rotthoff.home:advent-of-code/advent-of-code-framework.git`.

## Working agreements
Details in `docs/`; these apply to every task.
- Plan first, then approve: plan every task (read-only exploration, a written plan, explicit approval via ExitPlanMode) before editing any file; each commit and merge request is then approved separately (constitution Principle IX). See `docs/working-agreements.md`.
- On "shut down" / "prepare to shut down", write a notes file (`## decisions`, `## todo`, `## gitlab`, `## plans`; no secrets) and run `uv run python tools/session_snapshot.py --notes <file>`: it writes the restore snapshot to `local/session-state/<UTC timestamp>/` and scans it for token-like text (list what expires and must be reloaded). See `docs/session-handoff.md`.
- Create branches only with `/gl-branch`. Update the user acceptance test record (`docs/user-acceptance-testing.md`) only from outcomes the owner reports; never mark a case Pass yourself.

## Git workflow
- `main` is protected. Never commit or push to it; all changes reach `main` through merge/pull requests (the GitHub mirror only copies `origin/main`).
- Branch names: `<feature#>-<NNN>-<descriptive-name>`.
  - Work before any feature starts is feature `000`.
  - `NNN` increments for each branch created within or after a feature (`000-001-…`, `000-002-…`).
  - A branch that develops a feature itself always uses `NNN` = `000` (e.g. `001-000-multi-user-support`).
- Commit, push, and open merge requests only when asked, and present each commit message and each merge request (title, description, target branch) for approval before executing it. Approval of a plan does not carry over.
- Old branches are retained and never automatically deleted: never delete a local or remote branch, and never use `--remove-source-branch` / "delete source branch", unless the user explicitly names the branch to delete.

## GitLab skills
Project skills in `.claude/skills/`, all user-invoked only (`disable-model-invocation: true`) and all bound by `.claude/gitlab-skill-rules.md` (approval first, branches retained, no settings changes):
- `/gl-branch` – create the next `<feature#>-<NNN>-<name>` branch (local only).
- `/gl-sync` – fast-forward `main` after a merge; lists merged branches, never deletes any.
- `/gl-mr` – run checks, then push and open a merge request after you approve the text.
- `/gl-ci` – lint, author, and inspect the GitLab pipeline (`.gitlab-ci.yml`).
- `/gl-issue` – create, list, view, or comment on issues; feature numbers are independent of issue numbers.
- `/gl-review` – read MR review threads and propose fixes.

GitLab settings (changed in the UI by the project owner, never by Claude): `main` push access is "No one" (done, verified). "Pipelines must succeed" is enabled (set by the owner on 2026-11-15; a runner works and pipelines run on every push), so a merge needs a green pipeline. The project token still cannot list runners (403); check Settings > CI/CD > Runners in the UI.

## Assistant skills and plugins
- `python` and `pytest` (in `.claude/skills/`): project-agnostic skills the assistant uses when Python code or tests are written, edited or reviewed; please use them for that work. The project's own rules (this file, `PYTHON.md`, `LOGGING.md`, `PYTEST.md`, the constitution) take precedence over them. `/pytest extract-behavior <path>` writes the behavior files under `behavior/` (`PYTEST.md` section 8).
- Plugins (`enabledPlugins` in `.claude/settings.json`): enabled are `modern-python` (its `uv` PATH shim), `pr-review-toolkit` and `skill-creator`. The others (`ecc`, `gitlab`, `git-pr-workflows`, `feature-dev`, `unit-testing`, `developer-essentials`, `comprehensive-review`, `tui-master`, `python-development`) are set to `false`, not deleted, because this project does not use them and they load hundreds of skills and agents. To use one again, set its entry to `true` and restart once.

## Layout
- `src/aoc_framework/` – local enhancements to aocd (`users`, `cache`, `site`); the installable package (distribution `advent-of-code-framework`, one project file, `uv build`). Its only outside reads are the project file, the data folder and the browser probe; guard tests (`tests/aoc_framework/package`, one allow-list file) enforce this. Extend aocd here; never modify the upstream package.
- `tools/` – repository scripts (not a package, standard library only, no `__init__.py`, never built into the distribution or imported by the framework); today `tools/session_snapshot.py` (the shutdown snapshot), `tools/release.py` (the version bump and change-log entry, run as `uv run python -m tools.release`), `tools/history_audit.py` with its data file `tools/history_audit.toml` (the read-only audit of the whole git history before publication, run as `uv run python -m tools.history_audit`), `tools/registry_check.py` (the registry check of the publish job) and `tools/release_files.py` (copies a published version's files from the registry for its GitHub Release and checks it, run as `uv run python -m tools.release_files`). Their tests are in `tests/tools`.
- `tests/` – laid out as the testing standard `PYTEST.md` says: `tests/aoc_framework` and `tests/tools` mirror `src/aoc_framework` and `tools/`; the Gherkin scenarios are in `tests/bdd/<NNN-slug>/` (one folder per specification, feature file and `test_<topic>_bdd.py` side by side, registered by `tests/bdd/conftest.py`); shared fixtures and steps are in `tests/support/`; `tests/infrastructure/` is flat and holds the repository-level checks and the test tooling (mark `infrastructure`). See Testing.
- `CHANGELOG.md` – the change log of the framework, newest first; each feature is one MINOR release, and the entry is added with the bump by `tools/release.py` in the feature's close-out merge request (guard V2: its newest entry equals `VERSION`).
- `coverage/` – gitignored coverage reports (HTML, XML, data file), at the project root; a per-version run writes to `coverage/py<NN>/`.
- `python/` – gitignored interpreters and per-version environments (see Tooling), at the project root.
- `aoc-data/` – gitignored runtime data at the project root: per-user tokens, the program settings `config.json` (repaired only by the explicit and owner-invoked `repair_settings`, with a dry run; never call it from code, tests or background jobs), private per-account caches in `<account id>/<year>/` (inputs, answers, solved pages), and the shared `prose/<year>/` (cleaned initial pages) and `examples/<year>/` (example data only).
- `local/` – gitignored machine-local scratch files, at the project root.
- `docs/` – project documents: working agreements, session handoff, and user acceptance testing (see `docs/README.md`).

## Tooling
- Python 3.13, 3.14 and 3.15 are supported; 3.15 (`.python-version`) is the development default, managed by uv: `uv sync`, `uv run pytest`. The other interpreters live in the git-ignored `python/` folder (`uv python install 3.13 3.14 3.15 --install-dir python`; one environment per version, `python/venv-<V>`). CI runs `lint` and `test` once per version and writes `coverage/py313`, `coverage/py314` and `coverage/py315`; Ruff runs once, at the `py313` target.
- Ruff (primary lint/format/type-annotation checks) and Pyrefly (secondary type checker) are used from the global install (both, pytest and coverage include `tools/`): `ruff check .`, `ruff format .`, `pyrefly check`. Same for `pre-commit` and `specify` (Spec Kit, skills `/speckit-*`). Do not add them as project dependencies.
- Imports resolve through `pythonpath = ["src"]` (e.g. `from aoc_framework.users import get_user`); `uv sync` also installs `aoc_framework` as an editable package.
- Build and install: `uv build` writes a wheel and an sdist to the git-ignored `dist/` (offline-capable, publishes nothing); `uv pip install dist/*.whl` installs the wheel. A version bump is made by `tools/release.py` (dry run by default, `--apply` writes `_about.py`, `pyproject.toml`, `uv.lock` and `CHANGELOG.md`; it never commits or tags; by hand: edit `_about.py` and `pyproject.toml` together, then `uv lock`, and add the entry); a new dependency also needs `allowlists.py` and a constitution amendment; a uv bump touches `.gitlab-ci.yml`, the dev group and `[build-system]` (README, "Maintaining").
- Publishing: the distribution goes only to this project's own GitLab package registry, by the manual `publish` job of `.gitlab-ci.yml` (main only, never started by itself) and only after the owner's audit of the whole history passes (`uv run python -m tools.history_audit`, status 0; run by the owner, never from CI). Before each commit the assistant runs it with `--staged --message FILE`. Accepted findings live only in `tools/history_audit.toml`, one reviewed entry at a time. The release flow is in `docs/working-agreements.md`, section 7. After a merge, `main` and new tags are pushed by hand to the `github` mirror (see section 7). After the install check, the registry's files of the version are attached to its GitHub Release (same sha256, `tools/release_files.py`, an approved `gh release create … --verify-tag`).
- Ruff runs with `select = ["ALL"]` plus a minimal justified ignore list; keep it that way.
- Code is fully type-annotated (Ruff `ANN`). Tests use sample or made-up data only.
- The Python standard is [PYTHON.md](PYTHON.md) (supported versions and the per-version check, call formatting, types, Google docstrings, import sections, class layout, errors, 88 columns) and the logging standard is [LOGGING.md](LOGGING.md) (a library emits records and never configures logging); the constitution (Principle VI) governs. They are not repeated here; guard tests enforce them.
- Add short comments for complex code (explain why, not what). The labelled `# Arrange` / `# Act` / `# Assert` comments of a test are the one exception (Arrange/Act/Assert, see `PYTEST.md`).
- The project's own code and tests call framework functions and methods by keyword, every argument named (Principle VI); a guard test enforces it (`tests/infrastructure/test_call_sites.py`: imported names and constructors strictly, method names by a documented name heuristic; a call through a local alias is not followed). Framework parameters are positional-or-keyword (no bare `*`, no `kw_only`): outside callers may pass arguments by position, in the documented order.
- DRY: put shared logic in `src/aoc_framework`; never copy-paste it across modules.

## Testing
- The testing standard is `PYTEST.md` (layout, marks, style, BDD, behavior files); the constitution (Principle VIII) governs. It is not repeated here. Async tests also get `@pytest.mark.asyncio` (pytest-asyncio, strict mode).
- No network: pytest-socket blocks everything except loopback. Use mocks, made-up fixtures, or a loopback `pytest-httpserver`. Use time-machine for clocks, pytest-mock for mocking, hypothesis for property tests.
- Coverage must be at least 90% (branch coverage over `src/aoc_framework` and `tools/`); the gate runs in pytest and pre-commit. Reports go to `coverage/`.
- Write tests first (red, then green). Test data is made up, never real puzzle text or inputs.
- Style guard (`tests/infrastructure/test_test_style.py`): every test has a docstring and the labels, every BDD step a docstring; the guard is strict (no list of excused files), and Ruff's `ANN`/`D` rules apply to every test. The behavior-file guard (`tests/infrastructure/test_behavior_files.py`) is strict too: every module of `src/aoc_framework` and `tools/` has its file under `behavior/`.
- Tests run in parallel (xdist) and in random order (pytest-randomly), so they must be independent.
- Commands: `uv run pytest`, `uv run pytest -m unit`, `-m integration`, `-m bdd`, `-m infrastructure`; `--run-debug` or `--run-all` to include the `debug` tests; `--gherkin-terminal-reporter` for readable BDD output; `-n 0` for a serial run.
- HTML report, on demand only: `uv run pytest --html=local/reports/report.html --self-contained-html` (never commit reports).

## Multi-user
- "Multi-user" means several Advent of Code accounts of one owner, not several people. Project code obtains users only through `aoc_framework.users` (`get_user(name=...)`, always named). Never use `aocd.data`, `aocd.get_data()` without a session, the `AOC_SESSION` variable, or `aoc-data/token`.
- Local names are derived from the account (`<provider>-<account name>`), never typed. Accounts are created only after verification, by `sign_in()` or `enter_token()`; `add_user` and `replace_token` are internal (`aoc_framework.users.registry`) and not public.
- Never log, print, read aloud, or commit tokens; messages show at most the last four characters. Do not read `aoc-data/accounts.json` (it holds every token; it replaced `tokens.json` and `users.json`, which are kept untouched as a backup).
- `sign_in`, `enter_token` and `refresh_token` are explicit and interactive only: never call them automatically, from tests, CI, or background code.
- The data folder is chosen by `configure_aocd(data_dir=...)`, then the absolute variable `AOC_FRAMEWORK_DATA_DIR`, then the checkout's `aoc-data/`; with none the operation raises `DataFolderNotFoundError`. A raw `AOCD_DIR` is ignored, and a second different explicit folder is refused.
- Tests use the `fake_owner_of`, `loopback_advent`, and fake-driver fixtures defined in `tests/support/` (registered by the conftests under `tests/aoc_framework/`); they never use the network or a real browser.

## Rules
- GitLab (`origin`) is the only place where changes are made. Only the code and the tags also go to the public GitHub repository (remote `github`), by a hand-run, approved push that is never forced, after the history audit passed on the pushed commit (`docs/working-agreements.md`, section 7). Distributions go only to the project's own GitLab package registry; their unchanged files (the same sha256) may also be attached to the GitHub Release of their tag by an approved, hand-run upload (constitution 3.3.0); any other registry needs its own decision.
- Never commit tokens, `.env` files, puzzle text, or puzzle inputs (Advent of Code asks that puzzle text and inputs not be redistributed). `.env` is gitignored.
- Multiple Advent of Code users are a core requirement: tokens, inputs, and caches are per user.
- Automation against adventofcode.com must cache responses, throttle requests, and send a descriptive User-Agent.
