# Quickstart: Foundations for a Publishable Framework

Developer commands and optional owner checks (Bash; the owner's shell default stays PowerShell 7, so confirm before using these). Details of each contract are in `contracts/`. Every block says its working folder. No acceptance run is written by this plan (research R-12).

## Developer checks (working folder: the repository root)

```bash
uv sync                                    # editable framework, dev tools
uv run pytest                              # whole suite, coverage gate 90% (branch) over src and tools
uv run pytest --no-cov tests/repository tests/aoc_framework/users/public_api tests/aoc_framework/site/package tests/aoc_framework/cache/public_api        # call-site and keyword-only guards, signature pins, annotation guards (--no-cov: a partial run cannot reach the 90% gate)
uv run pytest --no-cov tests/tools         # the snapshot script
uvx ruff@0.17.4 format --check . && ruff check . && pyrefly check
```

## Positional and keyword calls (working folder: the repository root)

```bash
uv run python -c "from aoc_framework.users.store_core import validate_name; import inspect; print(inspect.signature(validate_name)); print(validate_name('me'))"
```

The signature shows no `*`, and the positional call `validate_name('me')` works in this throwaway command; inside the repository the guard would reject it.

## Annotations (working folder: the repository root)

```bash
uv run python -c "import inspect, typing; import aoc_framework.site as s; print(inspect.signature(s.set_request_gap)); print(typing.get_type_hints(s.set_request_gap))"
```

Both calls print without an error for every public name (the guard test covers all of them).

## Settings repair (a throwaway data folder, never the real `aoc-data/`)

```bash
mkdir -m 700 /tmp/aocfw-006-data
AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-006-data uv run python -c "from aoc_framework.site import repair_settings; print(repair_settings(dry_run=True))"   # nothing is written; the report names what would be done
AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-006-data uv run python -c "from aoc_framework.site import repair_settings; print(repair_settings())"                 # creates config.json with the defaults
printf 'not json' > /tmp/aocfw-006-data/config.json
AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-006-data uv run python -c "from aoc_framework.site import repair_settings; print(repair_settings())"                 # a backup config.json.damaged-<timestamp> is kept
ls -l /tmp/aocfw-006-data                                                                                                                                 # modes -rw-------
rm -rf /tmp/aocfw-006-data
```

The reports list actions by key or file name and show no value.

## The flaky test (working folder: the repository root)

```bash
# Reproduce first (before the fix): run it many times in parallel while the CPU is busy.
for i in $(seq 1 100); do uv run pytest --no-cov -q -n 4 -p no:randomly tests/aoc_framework/site/settings/unit/test_settings_set.py::test_any_valid_number_round_trips || break; done
```

Run a CPU burner in a second terminal (for example `yes > /dev/null` once per core) and stop it afterwards. The slice records the failure text, applies the test-only fix, and repeats the loop to 100 clean runs (SC-006).

## The shutdown snapshot (working folder: the repository root; only on the owner's words "shut down")

```bash
uv run python tools/session_snapshot.py --notes local/session-notes.md
ls local/session-state; cat local/session-state/LATEST
grep -rPl 'session=[0-9a-fA-F]{20,}|glpat-[A-Za-z0-9_-]{10,}|(?<!sha256:)[0-9a-fA-F]{64,}' local/session-state/$(cat local/session-state/LATEST)     # prints nothing (-P: ERE has no lookbehind, grep -E would exit 2 and print nothing)
```

The notes file holds the judgement sections written by the assistant (`## decisions`, `## todo`, `## gitlab`, and `## plans` naming the active plan files under `~/.claude/plans/`); the script scans them before any copy, then writes them into the snapshot.

## Mutation run for the guards (scratch, not committed)

A copy of the repository with planted cases (a positional call of each kind, a `*` in a signature, a framework import of `tools`) is scanned with `REPOSITORY_ROOT=<copy> uv run pytest --no-cov tests/repository`; every planted case must fail naming file, line and rule. The driver is kept in the session scratchpad.
