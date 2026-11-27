# Quickstart: Self-Contained and Installable Framework

Developer commands and the owner's acceptance commands (Run 6, Bash, `python -c`, never a here-document for an interactive command). Details of each contract are in `contracts/`. Every block says its working folder.

## Developer checks (working folder: the repository root)

```bash
uv sync                                   # installs the framework as an editable package
uv run pytest                             # whole suite, coverage gate 90% (branch)
uv run pytest --no-cov tests/aoc_framework/package tests/repository     # boundary guards, project file, build contents, three-situation scenario (--no-cov: a partial run cannot reach the 90% gate)
uvx ruff@0.17.4 format --check . && ruff check . && pyrefly check
```

## Build and inspect (working folder: the repository root)

```bash
REPO=$PWD                                 # the repository root, used by the commands below
rm -rf dist                               # no stale wheel; dist/ is gitignored
uv build                                  # wheel and sdist into dist/
WHEEL=$(ls "$PWD"/dist/advent_of_code_framework-*.whl)      # an absolute path; exactly one wheel after the clean-up
unzip -l "$WHEEL"                         # only aoc_framework/ and the dist-info folder
unzip -p "$WHEEL" '*/METADATA' | grep -E '^(Name|Version|License-Expression|Requires-Dist):'
tar -tzf dist/advent_of_code_framework-*.tar.gz       # no aoc/, utils/, tests/, specs/, docs/, aoc-data/
```

The tests use the offline form `uv build <repository> --wheel --no-build-isolation --offline --python <python> --out-dir <tmp>/dist`.

## The shared scenario (the same text in all three situations)

```bash
SCENARIO=$(cat <<'PY'
import sys
import aoc_framework
from aoc_framework.site.identity import user_agent
from aoc_framework.users import list_users
from aoc_framework.users.paths import data_dir, find_checkout_root

print("python", sys.version_info[:3])
print("version", aoc_framework.__version__)
print("agent", user_agent(contact_email=""))
print("data", data_dir())
print("users", list_users())
print("file", aoc_framework.__file__)
print("checkout", find_checkout_root())
PY
)
```

Run it with `AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data` set (an absolute path; create the folder first with `mkdir -m 700 /tmp/aocfw-run6-data`: the framework creates only the files inside it, and only when something is written).

- **Checkout** (working folder: the repository root): `AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data .venv/bin/python -c "$SCENARIO"`
- **Source copy** (working folder: `/tmp`; no installation, no project file):

```bash
rm -rf /tmp/aocfw-run6-src && mkdir -p /tmp/aocfw-run6-src && cp -r src/aoc_framework /tmp/aocfw-run6-src/      # from the repository root
SP=$(.venv/bin/python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])")                        # third-party libraries only
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "$SCENARIO")
```

- **Installed** (working folder: `/tmp`; a throwaway environment outside the repository):

```bash
uv venv --python 3.15 /tmp/aocfw-run6-venv && uv pip install --python /tmp/aocfw-run6-venv/bin/python "$WHEEL"      # WHEEL from the build step, an absolute path
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data /tmp/aocfw-run6-venv/bin/python -c "$SCENARIO")
```

Expected in all three: the same `version`, the same `agent` line `advent-of-code-framework/<version>` (the version of `aoc_framework.__version__`), `data /tmp/aocfw-run6-data`, `users []`; only the `python`, `file` and `checkout` lines differ (the source copy and the installed package print `checkout None`, and a `file` path inside the copy or the throwaway environment).

## Data folder rules to try (working folder: `/tmp`, same `SP` as above)

```bash
(cd /tmp && PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "import aoc_framework.users; from aoc_framework.users.paths import resolve_data_dir; print('imported'); print(resolve_data_dir())")
(cd /tmp && AOCD_DIR=/tmp/other PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "import aoc_framework.users; from aoc_framework.users.paths import data_dir; print(data_dir())")
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "import aoc_framework.users; from aoc_framework.users.paths import data_dir; print(data_dir())")
```

With no variable, no argument and no checkout, the import succeeds and prints `imported`, then `resolve_data_dir()` stops with `DataFolderNotFoundError` and creates nothing. In the second command a raw `AOCD_DIR` is ignored: it also stops with the error. In the third command the variable names `/tmp`, which is not owned by the user and is not a data folder, so it stops with `DataFolderRejectedError` naming the variable. With `AOC_FRAMEWORK_DATA_DIR` set to the absolute path of a new or empty folder the first two print that folder; `configure_aocd(data_dir=...)` chooses a folder from code.

## Token sweep (working folder: the repository root)

```bash
rm -rf /tmp/aocfw-run6-unpack && mkdir -p /tmp/aocfw-run6-unpack/wheel /tmp/aocfw-run6-unpack/sdist
unzip -q "$WHEEL" -d /tmp/aocfw-run6-unpack/wheel && tar -xzf dist/advent_of_code_framework-*.tar.gz -C /tmp/aocfw-run6-unpack/sdist
grep -rlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data --exclude-dir=local     # prints nothing (uv.lock hashes are shorter)
grep -rEn '[0-9a-f]{64,}|session=' /tmp/aocfw-run6-unpack                                                         # prints nothing
grep -rn 'session=' src/aoc_framework                                                                              # prints nothing
grep -rliE '[0-9a-f]{96,}' local/session-state                                                                    # prints nothing (the shutdown snapshots; the first scan excludes local)
rm -rf /tmp/aocfw-run6-*                                                                                           # cleanup of every temporary path of Run 6
```

## Owner acceptance (Run 6, Bash)

Each case is written in full in `docs/user-acceptance-testing.md` (task T033): **UAT-59** build following the README, inspect the wheel (licence, dependencies) and install it; **UAT-60** source copy; **UAT-61** data folder by variable, the error with none, and a raw `AOCD_DIR` ignored; **UAT-62** the identification text is the same in all three situations; **UAT-63** no token anywhere (the sweep above: the working tree and the unpacked archives), modes, leftovers, git; **UAT-64** the boundary: copy the repository, append `import utils` to a framework module in the copy and run `BOUNDARY_SCAN_ROOT=<copy> uv run pytest --no-cov tests/aoc_framework/package`, which must fail naming the file, the line and rule B1; optional **UAT-65** a version mismatch in a copy of the project file makes guard V1 fail (`REPOSITORY_ROOT=<copy> uv run pytest --no-cov tests/repository/unit/test_project_consistency.py`). Each case repeats the definitions of `REPO`, `WHEEL`, `SP` and `SCENARIO` that it uses, so it can run in a fresh shell. Results are recorded only from the owner's reports.
