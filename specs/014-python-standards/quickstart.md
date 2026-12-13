# Quickstart: validating the feature

Runnable checks, in the order of the branches. Each refers to a contract instead of repeating it. Run from the project root; nothing here edits a file or reads a token.

## Prerequisites

- uv installed; Ruff, Pyrefly and pre-commit from the global install; no network needed for the tests.
- Interpreters 3.13, 3.14, 3.15 under `python/` (after branch 014-003): `uv python install 3.13 3.14 3.15 --install-dir python`.

## After 014-001 (skills and plugins), once restarted

1. The assistant's skill list shows `python` and `pytest`, and not `extract-python-behavior`.
2. No agent, skill or command of a disabled plugin is listed ([contracts/plugin-settings.md](contracts/plugin-settings.md), which also holds the recovery steps).
3. `uv run pytest -m infrastructure` passes.
4. `/pytest extract-behavior <a module path>` writes a behavior file under `behavior/` ([contracts/skill-invocation.md](contracts/skill-invocation.md)).

## After 014-002 (removal)

1. `ls src` lists `aoc_framework` only.
2. `uv build` writes a wheel whose file list equals the list from before the removal.
3. A search of tracked text for the two removed folder names finds only the "Removed-folder allow-list" of [data-model.md](data-model.md).

## After 014-004 to 014-006 (syntax)

1. Guard G-0 passes for the trees that have joined it: the package and tools after 014-004, `tests/aoc_framework` and `tests/tools` after 014-005, all of `tests/` after 014-006; planting a `lazy import` in a temporary copy of each joined tree makes it fail with file and line ([contracts/guards.md](contracts/guards.md)).
2. The package and its tests import and run on 3.13.

## After 014-004 (syntax, package and tools)

1. `ruff format --check .` and `ruff check .` pass with the Ruff target `py313` and the interim exclusion of the unrewritten test trees (they prove nothing about files that do not parse), and the constitution reads 4.2.0.
2. The package and tools compile on 3.13 and 3.14 (the subset method recorded in [research.md](research.md) R-02).

## After the amendments

- 4.1.0 (after 014-002): the constitution names `aoc_framework` and `tools/` only. The structural-comment exception (after 014-008) and the Principle VI pointer (after 014-016) each appear in the constitution text and in `test_constitution.py`.

## After 014-007 (versions)

1. For each version, the four commands of [contracts/version-check.md](contracts/version-check.md) exit 0 with coverage at least 90%; the three coverage folders exist and differ.
2. The pipeline shows `lint` and `test` once per version and `publish` once.
3. A fresh environment per version installs the wheel and imports `aoc_framework`.

## After 014-008 to 014-011 (sections, layout, logging)

1. Guards G-1, G-2, L-1, L-2 and L-3 pass on the tree and fail on a planted violation.
2. A program that imports `aoc_framework` and configures nothing shows no log output and no "no handlers" warning; with `logging.basicConfig(level=logging.DEBUG)` it shows the package's records.
3. The collected-test count equals the count before the branch plus the tests the branch added.

## After 014-012 to 014-016 (audits, remediation, documents)

1. The A2 counts repeat the A0 counts per tree; every finding is fixed or accepted with a recorded reason; none is open.
2. `PYTHON.md` and `LOGGING.md` exist at the root and are linked from `CLAUDE.md`.

## After 014-017 (release)

1. `CHANGELOG.md` has a 0.6.0 entry and the version guard passes.
2. The owner-run history audit exits 0 on the final commit.
3. The registry holds 0.6.0; it installs and imports on 3.13, 3.14 and 3.15; the GitHub Release has the same files (same sha256).
