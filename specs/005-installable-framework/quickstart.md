# Quickstart: Self-Contained and Installable Framework

Developer commands and the owner's acceptance sketch. Details of each contract are in `contracts/`.

## Developer checks

```bash
uv sync                                   # installs the framework as an editable package
uv run pytest                             # whole suite, coverage gate 90% (branch)
uv run pytest tests/aoc_framework/package tests/repository     # boundary guards, project file, build contents, three-situation scenario
uvx ruff@0.17.4 format --check . && ruff check . && pyrefly check
```

## Build and inspect

```bash
uv build                                  # wheel and sdist into dist/ (gitignored)
unzip -l dist/advent_of_code_framework-*.whl          # only aoc_framework/ and the dist-info folder
tar -tzf dist/advent_of_code_framework-*.tar.gz       # no aoc/, utils/, tests/, specs/, docs/, aoc-data/
```

Offline form used by the tests: `uv build --wheel --no-build-isolation --out-dir <dir>`.

## The shared scenario in each situation

```bash
# checkout
AOC_FRAMEWORK_DATA_DIR=/tmp/aoc-demo-data uv run python -c "from aoc_framework.site.identity import user_agent; print(user_agent(contact_email=''))"
# source copy (no installation, no project file next to it)
mkdir -p /tmp/aoc-src-copy && cp -r src/aoc_framework /tmp/aoc-src-copy/
SP=$(uv run python -c "import site; print(site.getsitepackages()[0])")   # third-party libraries only
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aoc-demo-data PYTHONPATH=/tmp/aoc-src-copy:$SP uv run --no-project python -S -c "from aoc_framework.site.identity import user_agent; print(user_agent(contact_email=''))")
# installed (throwaway environment outside the repository)
uv venv /tmp/aoc-venv && uv pip install --python /tmp/aoc-venv/bin/python dist/advent_of_code_framework-*.whl
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aoc-demo-data /tmp/aoc-venv/bin/python -c "from aoc_framework.site.identity import user_agent; print(user_agent(contact_email=''))")
```

Expected, in all three: `advent-of-code-framework/<version>` (the version of `aoc_framework.__version__`). Interactive commands (sign-in, token entry) use `python -c`, never a here-document.

## Data folder rules to try

```bash
(cd /tmp && PYTHONPATH=/tmp/aoc-src-copy:$SP uv run --no-project python -S -c "import aoc_framework.users; from aoc_framework.users.paths import resolve_data_dir; print('imported'); print(resolve_data_dir())")
```

With no variable, no argument and no checkout the import succeeds and prints `imported`, then `resolve_data_dir()` stops with `DataFolderNotFoundError` and creates nothing. With `AOC_FRAMEWORK_DATA_DIR` set to an absolute path it prints that folder; `configure_aocd(data_dir=...)` chooses a folder from code. (`-S` keeps the editable install's `.pth` from being applied; `SP` is set in the previous section.)

## Owner acceptance (Run 6, Bash)

UAT-59 build and inspect, install the wheel in a throwaway environment and run the scenario; UAT-60 source copy; UAT-61 data folder by variable and the error with none; UAT-62 the identification text is the same in all three; UAT-63 no token anywhere, modes, leftovers, git. Results are recorded only from the owner's reports.
