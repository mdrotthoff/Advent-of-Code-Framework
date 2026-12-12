# Advent of Code Constitution

## Core Principles

### I. Installable Framework, Workspace Solutions
The repository has one project file, which describes the distribution
`advent-of-code-framework`. Only the `aoc_framework` package is built into it; it is an
installable package that is also usable from a copy of its source. The solutions and helpers stay
in the repository, are not built into the package, and the project has no CLI. Source code MUST
live under `src/` in exactly three packages:

- `aoc` – puzzle solutions (`yYYYY/day_NN.py`, each exposing `part1` and `part2`) and common
  solution code (repository only).
- `aoc_framework` – local enhancements to aocd (the installable package). It is self-contained:
  it imports only the Python standard library, itself, and the third-party libraries declared as
  dependencies of the distribution (`advent-of-code-data`, `aocd-example-parser`, `urllib3`), and
  never `aoc` or `utils`; its only run-time reads outside its own tree are the project file
  (looked for only to find a checkout's data folder), the data folder, and the browser probe (the
  Firefox and snap locations that the sign-in looks for, in two listed modules); automated guard
  tests enforce this, and its tests under `tests/aoc_framework`, `tests/bdd` and `tests/support` follow the same boundary.
- `utils` – shared helper modules used to solve puzzles (repository only).

Solutions and helpers MAY import `aoc_framework`; the framework MUST NOT import them. Repository
tooling is not a package: scripts live in `tools/` at the project root, are not built into the
distribution, and are never imported by the framework. Tests live in
`tests/` and follow the layout of the testing standard (`PYTEST.md`, Principle VIII). The tests
of the framework (`tests/aoc_framework`), the BDD scenarios (`tests/bdd`) and the shared test
support (`tests/support`) follow the same boundary as the framework; the guard tests scan all
three trees.

### II. Pinned Toolchain
Python 3.15 is managed with uv. Ruff (lint and format) is the primary checker and MUST run with
all rules enabled by default (`select = ["ALL"]`) and a minimal, justified ignore list. Pyrefly is
the secondary type checker and pytest is the test runner. Ruff, Pyrefly, pre-commit, and `specify`
are used from the global install and MUST NOT be added as project dependencies. All checks MUST
pass before a commit.

### III. Typed, Tested Code
All code MUST carry full type annotations (Ruff `ANN`); testing is governed by Principle VIII.

### IV. Secrets and Puzzle Content Stay Out of Git
Tokens, `.env` files, puzzle text, and puzzle inputs MUST NOT be committed; Advent of Code asks
that puzzle text and inputs not be redistributed. Runtime data (per-user tokens, cached pages,
inputs) lives in a private data folder that is never committed: `aoc-data/`, gitignored at the
repository root, in a checkout, and a folder chosen by the user (an explicit argument or an
environment variable) for an installed package or a source copy. Machine-local scratch files live in
the gitignored root folder `local/`.

### V. Extend aocd, Don't Fork It
The upstream `advent-of-code-data` and `aocd-example-parser` packages MUST remain unmodified. Local
enhancements live in `src/aoc_framework` (`users`, `cache`, `site`). Multi-user support is
mandatory: tokens, inputs, and caches are per user. Automation against the Advent of Code site MUST
cache responses, throttle requests, and send a descriptive User-Agent.

### VI. Code Standards
All Python MUST follow PEP 8 and general coding standards, enforced by Ruff with all rules enabled
and by `ruff format` through pre-commit.

- Module, class, and method/function docstrings are REQUIRED (Google convention, Ruff `D`).
- Short explanatory comments MUST be added for complex code; they explain why, not what. The
  labelled comments `# Arrange`, `# Act` (or `# Act / Assert`) and `# Assert` in a test are
  structural labels required by the testing standard and are the one exception to this rule
  (Arrange/Act/Assert).
- The project's own code and tests MUST call functions and methods of `aoc_framework` by keyword,
  every argument named, with no exceptions (a guard test enforces this). Parameters of the
  framework are positional-or-keyword: no function or method of `aoc_framework`, public or
  private, declares keyword-only parameters, so outside callers may also pass arguments by
  position, in the documented order of the public signatures. Calls to the standard library and to
  other libraries follow their own conventions.
- Repository tools in `tools/` are held to the same standards (typed, documented, tested, keyword
  calls) and import only the standard library unless a dependency is approved below.
- Code MUST follow DRY. Shared logic goes in `src/utils` (puzzle helpers) or `src/aoc_framework`
  (site and aocd support) and is never copy-pasted across days or modules. Repeated logic is
  extracted on its second use. Helpers the framework needs live in `src/aoc_framework`, never in
  `src/utils`.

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
- Commits, pushes, and merge requests are made only when the user asks, and each commit message
  and each merge request (title, description, and target branch) MUST be presented for approval
  before it is executed. Approval of a plan or of a different action does not carry over.

### VIII. Testing Standards
The testing standard is the root document `PYTEST.md`, referenced by `CLAUDE.md`; it holds the
layout, the marks, the style of a test, the BDD layout, the shared test support and the behavior
files, and changes only by an approved merge request. This principle keeps the rules that bind
every test:

- Tests exist for `src/aoc_framework` and `tools/`; every non-empty module has unit and
  integration tests in `unit/` and `integration/` subfolders of a per-module folder under
  `tests/aoc_framework` or `tests/tools`. `src/aoc` and `src/utils` are examples, not part of the
  framework: they have no tests and no coverage requirement. Every test carries exactly one kind
  mark (`unit`, `integration`, `bdd`, `infrastructure`) matching its place; `slow`, `debug` and
  `flaky` stack on top. Markers are registered and `--strict-markers` is on.
- BDD: `src/aoc_framework` modules MUST also have BDD tests (pytest-bdd, Gherkin `.feature` files,
  marked `@pytest.mark.bdd`) tied to their Spec Kit acceptance scenarios; `PYTEST.md` says where
  they live. `aoc` and `utils` do not use BDD.
- Tests MUST NOT use the network: no test may contact adventofcode.com or any non-loopback host.
  HTTP is mocked, replayed from made-up fixtures, or served by a loopback test server. This is
  enforced by pytest-socket (`--disable-socket --allow-hosts=127.0.0.1,::1`) in the pytest
  configuration.
- Coverage MUST be at least 90% (branch coverage over `src/aoc_framework` and `tools/`),
  enforced by `--cov-fail-under=90` in the pytest configuration and therefore by pre-commit.
  Coverage reports (HTML, XML, data file) are written to the gitignored root `coverage/` folder
  and are never committed.
- Test-first: tests are written before the implementation, shown failing, then made to pass
  (red-green-refactor). The commit history of a branch SHOULD show tests before or together with
  the code.
- Parallel, random, and async: tests MUST be independent and safe under pytest-xdist and
  pytest-randomly (random order and seeds; no shared mutable state, per-test `tmp_path`,
  ephemeral loopback ports). Async tests use pytest-asyncio in strict mode
  (`@pytest.mark.asyncio` in addition to the kind mark: unit, integration, bdd or
  `infrastructure`). Time-dependent code (cache TTL, throttling, puzzle unlock) is tested with
  time-machine, never real sleeps. Collaborators are mocked with pytest-mock; HTTP integration
  tests use a loopback pytest-httpserver; hypothesis is used for property-based tests of parsing
  and cache-key logic. HTML reports (pytest-html) are generated only on demand into the
  gitignored `local/reports/` and are never committed.
- Conventions: sample or made-up data only (never real puzzle text or puzzle inputs); test names
  follow `test_<callable>_<condition>_<expected>`; tests follow Principle VI (docstrings,
  keyword arguments).
- Transitional clause (until feature 013 closes): every rule of `PYTEST.md` that its
  Transition status table lists as not yet enforced does not bind yet. That covers the legacy
  lists and the per-package Ruff lines, the old folders (`tests/infra`, `tests/repository`, the
  module `bdd/` folders, `tests/aoc`, `tests/utils`) and the old coverage option, and the trees
  `tests/bdd`, `tests/support` and `tests/infrastructure` until they exist. The close-out merge
  request deletes this clause.

### IX. Plan First, Approve Separately
Every task MUST be planned before any file is edited: read-only exploration, a written plan, and
explicit approval of that plan. Each commit (its message) and each merge request (title,
description, and target branch) MUST then be approved separately; approval of a plan does not carry
over to a commit, a push, or a merge request, and approval of one commit does not carry over to the
next. Rationale: edits, history, and the shared remote are hard to undo, so the owner decides each
step.

## Additional Constraints

- Dependency additions MUST be justified and MUST support Python 3.15. If a dependency does not,
  report it rather than lowering the Python version.
- The Ruff target is `py315`; fall back to `py314` only if `py315` is unsupported.
- Approved test plugins: pytest-cov (coverage), pytest-xdist (parallel runs), pytest-asyncio
  (async tests in strict mode; pytest-aio is intentionally not used to avoid overlap),
  pytest-bdd (Gherkin tests for the framework), pytest-socket (network blocking), pytest-mock
  (`mocker` fixture), time-machine (clock control), pytest-httpserver (loopback HTTP server),
  hypothesis (property tests), pytest-randomly (random order), pytest-html (on-demand reports).
- Approved runtime dependencies: advent-of-code-data (the puzzle library this project extends,
  Principle V), aocd-example-parser (its example-parser plugin) and urllib3 (imported directly by
  the framework).
- The distribution is built explicitly, locally or by the manual CI job of this project. It MAY be
  published, by that job and only after the history audit passes with no unaccepted finding, to the
  project's own GitLab package registry. A second git remote on GitHub MAY receive the code and the
  tags, by an approved, hand-run push that is never forced, only after the history audit passes on
  the pushed commit; it copies `main` from GitLab and never carries a commit that did not reach
  `main` through a merge request. The files that the job published MAY also be attached,
  unchanged and with matching hashes, to the GitHub Release of their tag, by an approved,
  hand-run upload after the install check; nothing is built for GitHub and no tag is created
  there. Publishing a distribution to any registry other than the project's own GitLab package
  registry requires its own amendment.

## Development Workflow

- Features follow the Spec Kit sequence: `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`,
  `/speckit-implement`.
- Tests are written first (Principle VIII).
- Every task follows Principle IX: plan, approve, then edit; each commit and merge request is
  approved separately.
- Pre-commit hooks (ruff check, ruff format, pyrefly, pytest) MUST pass.
- The 90% coverage gate MUST pass before a commit.
- Each branch is reviewed through a merge request before it reaches `main`.

## Governance

This constitution supersedes other practices. `CLAUDE.md` is runtime guidance only and MUST NOT
contradict it.

- **Amendments** go through a branch and merge request and update the **Last Amended** date.
- **Versioning** is semantic: MAJOR for removing or redefining a principle, MINOR for adding a
  principle or materially expanding guidance, PATCH for clarifications and wording.
- **Compliance**: every merge request reviewer verifies compliance with this constitution.

**Version**: 4.0.0 | **Ratified**: 2026-11-07 | **Last Amended**: 2026-12-12
