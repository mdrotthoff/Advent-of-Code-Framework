# Contract: Behavior Files

## Scope

In scope (41): the 32 non-`__init__` modules and the 4 non-empty `__init__.py` files of `src/aoc_framework`, and the 5 modules of `tools/`. Out of scope: `src/aoc`, `src/utils`, empty `__init__.py` files, test files.

## Layout

`behavior/<source path without .py>.md`, mirroring the source tree: `behavior/src/aoc_framework/users/naming.md`, `behavior/tools/release.md`, `behavior/src/aoc_framework/users/__init__.md`.

## Content

Written by the tracked skill `.claude/skills/extract-python-behavior`, which writes only under `behavior/` and never deletes a file; branch 013-017 amends the skill so that its tables carry a `tests` column that a re-run keeps. Per public callable a table; one row per case: condition, inputs, exact result or error, other observable effects, tests, note. A `NEEDS REVIEW` note is removed only by a person who has decided.

## The rule of work

1. When a module changes, run the skill on it after the code is complete; then complete the tests.
2. Review the diff of its behavior file: a changed row without a changed intent means the code changed behavior.
3. Every row names at least one test in its Tests column; a row without a test becomes a test, written first (red by a local, uncommitted mutation of the module), in the same merge request. A test that fails on correct behavior marks a defect: strict `xfail` with the issue number, the row stays `NEEDS REVIEW`, no code is fixed.
4. A code defect found while reading is raised as an issue (`/gl-issue`), not fixed inside a behavior-file merge request.
5. A spec scenario that changes behavior changes its behavior row and its BDD scenario in the same piece of work.

## The guard

`tests/infrastructure/test_behavior_files.py`: lists the in-scope modules from the file system; fails for a module without a file ("missing behavior file for …") and for a file whose module is gone ("orphan behavior file …"); `legacy_behavior.toml` lists modules not yet covered, can only shrink and is deleted at close-out. Own tests: a temporary tree with a covered module, a missing file, an orphan file, an empty `__init__.py` (skipped), a listed module that is already covered (fails), a listed module that no longer exists (fails), an entry count different from the recorded `maximum` (fails), a row without a named test (fails).
