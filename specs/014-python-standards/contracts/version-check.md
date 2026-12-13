# Contract: the per-version check and the CI matrix

## Local command (documented in `PYTHON.md`, no script)

The first two lines run once; the other lines run for each version `V` in `3.13`, `3.14`, `3.15`. From the project root, using the interpreter installed under `python/` and an environment for `V` under `python/` (never the working copy's `.venv`):

```text
ruff check .
ruff format --check .
uv run --python <V> python -c "import sys; assert sys.version_info[:2] == (3, <minor of V>), sys.version_info"
pyrefly check --python-version <V>
COVERAGE_FILE=coverage/py<V without dot>/.coverage uv run --python <V> pytest --cov-report=html:coverage/py<V without dot>/html --cov-report=xml:coverage/py<V without dot>/coverage.xml
```

Ruff runs once, with the checked-in target `py313` (it parses source and needs no interpreter of the version under test): at `py314` and `py315` `ruff format` rewrites `except (A, B):` to the unparenthesized form that guard G-0 forbids (confirmed with Ruff 0.17.7); `PYTHON.md` and the CI jobs must not copy a per-version Ruff target. `.python-version` (3.15) is tracked and stays; because it would otherwise win, every local command and CI job selects the interpreter explicitly (`UV_PYTHON=<V>` or `--python <V>` for `uv sync` and `uv run`) and the assertion line above proves which version ran; the spike (T038) records the working form in `research.md` R-02. Until the tests tree is clean (branch 014-006) 3.13 and 3.14 run only a subset (a compile check, an import smoke test of `aoc_framework`, pytest on the files that parse), recorded in `research.md` R-02; the full command applies from 014-006 and the settings of 014-007.

The default `addopts` stay for a plain `uv run pytest`; the per-version command overrides the data file and the report paths. The spike (014-003) confirms that a repeated `--cov-report` replaces the one in `addopts`. The 90% gate is never lowered; a drop on one version from version-dependent branches is a finding to fix. `.pre-commit-config.yaml` hooks run on the development version (3.15) only; the other versions are covered by this command and the CI matrix.

- Input: the project root and the version.
- Output: exit status 0 for each command; coverage at least 90% over `src/aoc_framework` and `tools/`; the reports in `coverage/py313`, `coverage/py314` or `coverage/py315`.
- The exact command lines (the uv invocations that select the interpreter and environment) are recorded in `research.md` R-02 by the spike (014-003) and the version settings (014-007), and written in `PYTHON.md` in branch 014-016 (FR-003 is met by that record until then).

## CI matrix (`.gitlab-ci.yml`)

| Job | Runs | Image | Output |
|---|---|---|---|
| `lint` | a matrix of three; Pyrefly in every entry, Ruff only in the 3.15 entry (one run, target `py313`) | `python:<V>-bookworm` | Ruff and Pyrefly results |
| `test` | once per version | `python:<V>-bookworm` | coverage in `coverage/py<V>` (the same overrides, artifact paths per version); the coverage figure of the 3.15 job feeds the badge |
| `publish` | once, manual, `main` only | `python:3.15-bookworm` | the distribution in the project's package registry |

Every job selects its interpreter explicitly (`UV_PYTHON`) and starts with the `sys.version_info` assertion. If an image cannot be pulled (for example 3.15), the owner decides whether the matrix skips that version and the version is tested locally. The merge gate "Pipelines must succeed" needs every matrix job green. Pyrefly's `python-version` is overridden per CI job; the checked-in value stays the development version.
