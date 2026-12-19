# Changelog

All notable changes to the framework (`advent-of-code-framework`, imported as
`aoc_framework`) are recorded here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the versions are
semantic. Each feature is one MINOR release; a fix-only release is a PATCH. While the
major number is 0, a MINOR release may change the interface.

New entries are made by `tools/release.py` in the close-out merge request of a feature
(see `docs/working-agreements.md`, section 7). The solutions (`aoc`), the helpers
(`utils`) and the repository tools (`tools`) are not part of the package and are not
listed here.

## [0.6.1] - 2026-12-19

### Fixed

- Every request to adventofcode.com now has a 10 second connect and a 30 second read timeout, so a site that never answers no longer holds a request for ever. A timeout is a `urllib3` error, which `submit_answer` already reports as a `SubmissionRequestError`.

### Changed

- The package now requires `aocd-example-parser>=2026.12.12` (it was 2026.12.4); `advent-of-code-data` stays at 2.2.1 and the framework is unchanged against it.
- The build backend is `uv_build>=0.14.0,<0.15` (uv 0.14.0), and the locked packages (`urllib3` 2.8.1 and the test and build tools) are at their latest releases.
- The docstrings of thirteen modules in `cache`, `site` and `users` gained the missing documented errors and arguments. No behavior changed.
- Repository only, not in the wheel: the behavior files under `behavior/` were resynced with the code, and the CI and skill pins are uv 0.14.0, ruff 0.17.8 and pyrefly 1.5.3.

## [0.6.0] - 2026-12-16

### Changed

- The package now supports Python 3.13, 3.14 and 3.15 (`requires-python` is `>=3.13`; it was 3.15 or later). The classifiers list 3.13 and 3.14 as well, and the test suite, the type check and the lint run on all three versions.
- The package adds one `NullHandler` to the `aoc_framework` logger, so an application that has not configured logging sees nothing. The logger names are unchanged: they follow the module names, and no log level changed.
- The module logger variable is now `logger` instead of `log` in seven modules (internal; the logger names are unchanged).
- The package source is laid out with three commented import sections and a fixed class member order, and its docstrings gained the missing `Args:` and `Raises:` sections. No behavior changed.
- Repository only, not in the wheel: the `python` and `pytest` skills for the assistant and the plugin switches in `.claude/settings.json`; the root standards `PYTHON.md` and `LOGGING.md`; constitution 4.3.0; the guards for newer syntax, import sections, class layout and library logging; the per-version CI jobs and coverage folders; timeouts and `Raises:` sections in `tools/`; and three audits of the code against the standards.

### Removed

- The repository folders `src/aoc` and `src/utils` (the solutions and helpers; they were never part of the package, which is built from `src/aoc_framework` only).

## [0.5.1] - 2026-12-05

### Changed

- The package now requires `advent-of-code-data>=2.2.1,<3` and `aocd-example-parser>=2026.12.4`; the framework was re-verified against aocd 2.2.1.
- The build backend is `uv_build>=0.13.13,<0.14` (uv 0.13.13).

## [0.5.0] - 2026-12-05

### Changed

- The project site in the package metadata (Homepage, Repository, Changelog, Issues)
  now points to the public GitHub repository, which mirrors the code and the tags.
  The GitLab project was renamed to `advent-of-code-framework`; the old address
  redirects.
- The Git install route now installs a tagged version from the public GitHub
  repository and needs no credentials. The package, its interface and the install
  route from the project's own GitLab package registry are unchanged.

## [0.4.0] - 2026-11-29

### Added

- Package metadata for a registry page: the README as the long description, the
  author, the keywords, the Python 3.15 classifier and the project URLs.
- The source distribution now holds the README (the change log stays out and is
  linked by address).
- Install instructions in the README: from the project's own GitLab package registry
  and, for a tagged version, straight from Git.

### Changed

- The distribution is published only to the project's own GitLab package registry,
  by a manual CI job and only after an audit of the whole git history passes
  (constitution 3.1.0). Version 0.3.0 was the first upload; nothing in the package
  itself changes.

## [0.3.0] - 2026-11-28

Feature 006, foundations for a publishable framework.

### Added

- `repair_settings(dry_run=False)` in `aoc_framework.site`: an explicit, owner-invoked
  repair of `config.json` (a missing file gets the defaults, missing keys are added,
  an unusable value is replaced by its default, a damaged file is kept as a backup and
  rewritten). It reports names and never values and is never called by a read.
- Tests that guard the interface: the call-site guard (the project's own code and tests
  call framework functions by keyword), the signature and annotation guards, and a
  run-time import guard.

### Changed

- Every function and method of the framework accepts positional arguments (no
  keyword-only marker remains) in a documented, tested parameter order; calls by
  keyword work as before.
- Annotations of public functions and methods resolve at run time, so
  `inspect.signature` and `typing.get_type_hints` work on `aoc_framework.users`,
  `.cache` and `.site`.
- The terminal and display error messages name the operation that raised them
  (`sign_in`, `enter_token` or `refresh_token`) and say that a here-document or pipe
  replaces standard input.

### Fixed

- The flaky property test `test_any_valid_number_round_trips` is deterministic.

## [0.2.0] - 2026-11-26

Feature 005, a self-contained and installable framework.

### Added

- `aoc_framework` is an installable distribution, `advent-of-code-framework`, built
  with `uv build` (wheel and source distribution, MIT licence). It carries its own name
  and version in `aoc_framework._about`.
- The data folder is chosen by `configure_aocd(data_dir=...)`, then the variable
  `AOC_FRAMEWORK_DATA_DIR`, then the checkout's `aoc-data/`; with none the operation
  raises `DataFolderNotFoundError`.
- Boundary guards: the package imports only the standard library, itself and its
  declared dependencies, and never `aoc` or `utils`; the permitted entries live in one
  allow-list file. A guard compares the versions of the package, the project file and
  the lock file.

### Changed

- The import name `framework` is now `aoc_framework`.
- A raw `AOCD_DIR` is ignored.

## [0.1.0] - 2026-11-07

Initial release; features 001 to 004 were developed under this version.

### Added

- Multi-user support (feature 001): several Advent of Code accounts of one owner,
  with private per-account tokens and plain-browser sign-in.
- Page caching (feature 002): a per-account cache of inputs, answers and solved pages
  and a shared cache of the initial pages and the examples, with an explicit refresh.
- Site interaction (feature 003): identification and request spacing, program
  settings in `config.json`, a per-account wait limit, an unlock guard and a typed
  `submit_answer` that waits when an answer is too soon.
- Account identity (feature 004): local names derived from the account
  (`<provider>-<account name>`), `sign_in()`, `enter_token()` and `refresh_token()`,
  and one combined private account file with automatic migration of the old files.
