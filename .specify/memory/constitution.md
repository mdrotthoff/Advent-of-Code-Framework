# Advent of Code Constitution

## Core Principles

### I. Workspace, Not a Package
The project is a non-installable uv workspace (`package = false`) with no CLI. Source code MUST
live under `src/` in exactly three packages:

- `aoc` – puzzle solutions (`yYYYY/day_NN.py`, each exposing `part1` and `part2`) and common
  solution code.
- `framework` – local enhancements to aocd.
- `utils` – shared helper modules used to solve puzzles.

Tests live in `tests/` and MUST mirror the layout of `src/`.

### II. Pinned Toolchain
Python 3.15 is managed with uv. Ruff (lint and format) is the primary checker and MUST run with
all rules enabled by default (`select = ["ALL"]`) and a minimal, justified ignore list. Pyrefly is
the secondary type checker and pytest is the test runner. Ruff, Pyrefly, pre-commit, and `specify`
are used from the global install and MUST NOT be added as project dependencies. All checks MUST
pass before a commit.

### III. Typed, Tested Code
All code MUST carry full type annotations (Ruff `ANN`). Every solution and framework module MUST
have tests. Tests MUST use sample or made-up data only, never real puzzle text or puzzle inputs.

### IV. Secrets and Puzzle Content Stay Out of Git
Tokens, `.env` files, puzzle text, and puzzle inputs MUST NOT be committed; Advent of Code asks
that puzzle text and inputs not be redistributed. Runtime data (per-user tokens, cached pages,
inputs) lives in the gitignored root folder `aoc-data/`. Machine-local scratch files live in the
gitignored root folder `local/`.

### V. Extend aocd, Don't Fork It
The upstream `advent-of-code-data` and `aocd-example-parser` packages MUST remain unmodified. Local
enhancements live in `src/framework` (`users`, `cache`, `site`). Multi-user support is mandatory:
tokens, inputs, and caches are per user. Automation against the Advent of Code site MUST cache
responses, throttle requests, and send a descriptive User-Agent.

### VI. Code Standards
All Python MUST follow PEP 8 and general coding standards, enforced by Ruff with all rules enabled
and by `ruff format` through pre-commit.

- Module, class, and method/function docstrings are REQUIRED (Google convention, Ruff `D`).
- Short explanatory comments MUST be added for complex code; they explain why, not what.
- Parameters MUST be passed as keyword arguments whenever possible. New functions declare
  keyword-only parameters (`*`) where practical; positional use is limited to single obvious
  arguments and well-known built-ins or library calls.
- Code MUST follow DRY. Shared logic goes in `src/utils` (puzzle helpers) or `src/framework`
  (site and aocd support) and is never copy-pasted across days or modules. Repeated logic is
  extracted on its second use.

### VII. Protected Main, Branch-and-MR Workflow, Branches Retained
`main` is protected. All changes MUST reach it through merge (pull) requests; nobody commits or
pushes to `main` directly.

- Branch names follow `<feature#>-<NNN>-<descriptive-name>`. Work before any feature starts is
  feature `000`. `NNN` increments for each branch created within or after a feature. A branch that
  develops a feature itself always uses `NNN` = `000`. This convention overrides Spec Kit's default
  branch naming (Spec Kit was initialized with `--no-git`).
- Old branches are retained and MUST NEVER be deleted automatically. No agent, script, hook, or
  tooling may delete a local or remote branch, and merge requests MUST NOT use "delete source
  branch" or `--remove-source-branch`. A branch is deleted only on an explicit human instruction
  naming that branch, each time.
- Commits, pushes, and merge requests are made only when the user asks.

## Additional Constraints

- Dependency additions MUST be justified and MUST support Python 3.15. If a dependency does not,
  report it rather than lowering the Python version.
- The Ruff target is `py315`; fall back to `py314` only if `py315` is unsupported.

## Development Workflow

- Features follow the Spec Kit sequence: `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`,
  `/speckit-implement`.
- Pre-commit hooks (ruff check, ruff format, pyrefly, pytest) MUST pass.
- Each branch is reviewed through a merge request before it reaches `main`.

## Governance

This constitution supersedes other practices. `CLAUDE.md` is runtime guidance only and MUST NOT
contradict it.

- **Amendments** go through a branch and merge request and update the **Last Amended** date.
- **Versioning** is semantic: MAJOR for removing or redefining a principle, MINOR for adding a
  principle or materially expanding guidance, PATCH for clarifications and wording.
- **Compliance**: every merge request reviewer verifies compliance with this constitution.

**Version**: 1.0.0 | **Ratified**: 2026-11-07 | **Last Amended**: 2026-11-07
