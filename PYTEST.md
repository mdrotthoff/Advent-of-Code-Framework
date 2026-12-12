# Testing standard for this repository

> **Status: in force** since constitution 4.0.0 (feature 013). Rules whose enforcement is
> not yet in place are listed in [Transition status](#transition-status), each with the
> branch that enforces it; that table is deleted when the transition ends. This file
> changes only by an approved merge request. `src/aoc` and `src/utils` are **excluded**
> from everything below: they are examples, not part of the framework.

## Contents

1. [Quick start](#1-quick-start)
2. [How the suite is organised](#2-how-the-suite-is-organised)
3. [Naming](#3-naming)
4. [Markers](#4-markers)
5. [Writing a test](#5-writing-a-test)
6. [Project rules from CLAUDE.md](#6-project-rules-from-claudemd)
7. [BDD scenarios](#7-bdd-scenarios)
8. [Behavior files](#8-behavior-files)
9. [Mocking and logging](#9-mocking-and-logging)
10. [Shared test support](#10-shared-test-support)
11. [Coverage](#11-coverage)
- [Appendix: mapping of the BDD files](#appendix-mapping-of-the-bdd-files)
- [Transition status](#transition-status)

## 1. Quick start

```bash
uv run pytest                          # everything except debug tests; coverage gate 90%
uv run pytest -m unit                  # one kind: unit | integration | bdd | infrastructure
uv run pytest -m "not slow"            # skip tests over 5 seconds
uv run pytest -m "not flaky"           # skip the quarantined tests
uv run pytest -m flaky                 # run only the quarantined tests
uv run pytest --run-debug              # also run the debug tests
uv run pytest --run-all                # debug and everything else
uv run pytest -n 0 -p no:randomly      # serial, fixed order (for debugging)
uv run pytest --no-cov                 # without the coverage gate
uv run pytest -m bdd --gherkin-terminal-reporter     # readable scenario output
uv run pytest --html=local/reports/report.html --self-contained-html   # on demand; never commit
```

A test run is parallel (xdist) and random-ordered (pytest-randomly), so every test must be
independent. The coverage gate is 90% (branch coverage; see [section 11](#11-coverage)).

## 2. How the suite is organised

```text
tests/
├── conftest.py            root rule: the mark must agree with where the test sits
├── aoc_framework/         mirrors src/aoc_framework: <package>/<module>/{unit,integration}/
├── tools/                 mirrors tools/: <module>/{unit,integration}/
├── bdd/                   one folder per spec; the mark `bdd` is allowed only here
│   ├── conftest.py        registers the shared fixtures and steps from tests/support/
│   └── <NNN-slug>/        named like the folder under specs/
│       ├── <topic>.feature
│       └── test_<topic>_bdd.py
├── support/               fixtures, doubles and steps shared by more than one tree
├── infrastructure/        flat guard tests of the repository (project file, versions, lock file,
│                          build contents, marker rules, ...); mark `infrastructure`
├── aoc/  utils/           NOT part of this standard (examples, to be removed)
```

- **Unit and integration tests** keep one folder per source module with `unit/` and
  `integration/` subfolders, for example `tests/aoc_framework/users/naming/unit/test_naming.py`.
  The tests are **not** moved under a `tests/src/` folder.
- **BDD tests** live only in `tests/bdd/<NNN-slug>/`, where the slug is the name of the
  spec folder under `specs/`. A feature file and its test file sit side by side.
- **Infrastructure tests** are flat in `tests/infrastructure/`, named
  `test_<what-it-guards>.py`. They test the repository itself, not a module.
- The mark, not the folder, says what a test is; the root `tests/conftest.py` fails any
  test whose mark and place disagree.
- `tests/aoc` and `tests/utils` follow none of the rules in this document.

## 3. Naming

| What | Rule | Example |
|---|---|---|
| Test file | `test_<module>.py` (BDD: `test_<topic>_bdd.py`; guards: `test_<what>.py`) | `test_naming.py` |
| Test function | `test_<callable>_<condition>_<expected>` | `test_derive_name_taken_name_gets_the_last_four_digits_of_the_id` |
| Fixture | the thing it returns, a noun | `held_names` |
| Parametrize id | a short phrase with `pytest.param(..., id=...)` | `id="accents"` |
| Feature file | the topic, lower case with underscores | `token_file_safety.feature` |

Behavior-file rows ([section 8](#8-behavior-files)) and test names follow each other: one
row, one or more tests, the test name saying the row's condition.

## 4. Markers

Exactly one of the first four marks on every test; the others stack on top.

| Mark | Meaning | Where it may be used |
|---|---|---|
| `unit` | one unit in isolation | `tests/aoc_framework/**/unit/`, `tests/tools/**/unit/` |
| `integration` | real collaborating modules | the `integration/` folders |
| `bdd` | a Gherkin scenario | `tests/bdd/` only |
| `infrastructure` | a guard of the repository | `tests/infrastructure/` only |
| `slow` | takes more than 5 seconds | anywhere; also carries its kind |
| `debug` | runs only on request (`--run-debug`, `--run-all`) | anywhere; also carries its kind |
| `flaky` | quarantined; fails now and then for a known reason | anywhere; listed below |

- `--strict-markers` stays on: an unregistered mark is an error.
- Async tests also get `@pytest.mark.asyncio` (strict mode).
- A `flaky` test needs an entry in this table, with the cause and the date. It still runs
  by default; `-m "not flaky"` leaves it out.

| Test | Cause | Since |
|---|---|---|
| *(none)* | | |

## 5. Writing a test

Principles (all of them are checked in review):

1. **The test fits the code**, not the other way round. Never weaken an assertion to
   make a test pass; a failing test is a finding.
2. **One behavior per test**, named by the condition and the expected result.
3. **Parametrize, never loop.** A loop hides which case failed.
4. **Exact values.** Assert the whole result; for an error, the exact anchored message
   (`match=f"^{re.escape(message)}$"`).
5. **Standalone functions**; no test classes.
6. **Independent tests.** No test relies on another or on order; use `tmp_path`,
   `monkeypatch` and fixtures, never a shared file or global.
7. **Tests first** (red, then green); data is made up.

### Docstrings, comments and annotations

- **Every test has a Google-style docstring**, one line saying what the test shows. A test
  file, helper, fixture and class has one too.
- **The body carries the labels `# Arrange`, `# Act` and `# Assert`**, separated by blank
  lines. With `pytest.raises` the Act and the Assert are one step: `# Act / Assert`.
  Other comments say *why*, not what (`CLAUDE.md`). The labels are a deliberate exception
  to that rule and `CLAUDE.md` says so.
- **Annotations are mandatory** on every test, helper and fixture wherever a type can be
  named: `-> None` on tests, every parameter typed (`MonkeyPatch`, `Path`,
  `pytest.CaptureFixture[str]`, `MockerFixture`, the project's own types). Use `Any` only
  where no better type exists, with the reason in a comment.
- Framework functions are called by keyword (see section 6).

### A plain case

```python
@pytest.mark.unit
def test_derive_name_github_account_returns_provider_and_name() -> None:
    """Derive the local name ``github-<name>`` from a GitHub account."""
    # Arrange
    account = details(provider="github", name="quillwright")

    # Act
    actual = derive_name(details=account)

    # Assert
    assert actual == "github-quillwright"
```

### Parametrized

```python
@pytest.mark.unit
@pytest.mark.parametrize(
    ("provider", "account_name", "expected"),
    [
        pytest.param("google", "Jane Q Example", "google-jane-q-example", id="spaces"),
        pytest.param("github", "José Núñez", "github-jose-nunez", id="accents"),
        pytest.param("twitter", "O'Brien_99", "twitter-o-brien-99", id="punctuation"),
    ],
)
def test_derive_name_account_name_is_folded_to_hyphenated_words(
    provider: str, account_name: str, expected: str
) -> None:
    """Fold the account name to lower-case ASCII words joined by hyphens."""
    # Arrange
    account = details(provider=provider, name=account_name)

    # Act
    actual = derive_name(details=account)

    # Assert
    assert actual == expected
```

### An exception

```python
@pytest.mark.unit
def test_derive_name_unsupported_provider_raises_name_not_derivable() -> None:
    """Refuse a provider that is not supported, and name it in the message."""
    # Arrange
    account = details(provider="mastodon", name="octocat")
    message = (
        "The sign-in provider 'mastodon' is not supported, so no local name can be "
        "derived; nothing was stored. Sign in with github, google, twitter or reddit."
    )

    # Act / Assert
    with pytest.raises(NameNotDerivableError, match=f"^{re.escape(message)}$"):
        derive_name(details=account)
```

### A fixture

```python
@pytest.fixture
def held_names() -> frozenset[str]:
    """Return the local names that other accounts already hold."""
    return frozenset({"github-octocat"})


@pytest.mark.unit
def test_derive_name_taken_name_gets_the_last_four_digits_of_the_id(
    held_names: frozenset[str],
) -> None:
    """Add the last four digits of the account id when the name is taken."""
    # Arrange
    account = details(provider="github", name="octocat", account_id="987654")

    # Act
    actual = derive_name(details=account, taken=held_names)

    # Assert
    assert actual == "github-octocat-7654"
```

### A property (hypothesis)

```python
@pytest.mark.unit
@settings(max_examples=50)
@given(
    provider=st.sampled_from(SUPPORTED),
    account_name=st.text(max_size=60),
    account_id=st.from_regex(r"[1-9][0-9]{0,11}", fullmatch=True),
)
def test_derive_name_any_account_gives_a_valid_name_of_at_most_32_characters(
    provider: str, account_name: str, account_id: str
) -> None:
    """Derive a valid local name of at most 32 characters for any account."""
    # Arrange
    account = details(provider=provider, name=account_name, account_id=account_id)

    # Act
    actual = derive_name(details=account)

    # Assert
    validate_name(name=actual)
    assert len(actual) <= 32  # the documented limit of a local name
```

### The environment and the file system

```python
@pytest.mark.unit
def test_resolve_data_dir_variable_chooses_the_data_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Choose the folder named by the environment variable when no argument is given."""
    # Arrange
    monkeypatch.setenv(ENV_FRAMEWORK_DATA_DIR, str(tmp_path))

    # Act
    actual = resolve_data_dir()

    # Assert
    assert actual == tmp_path
```

### Something that must not leak (logging)

```python
@pytest.mark.unit
def test_mask_token_shows_at_most_the_last_four_characters() -> None:
    """Show a token only as its last four characters."""
    # Arrange
    token = "0123456789abcdef"  # made up

    # Act
    actual = mask_token(token=token)

    # Assert
    assert actual == "...cdef"
```

The helper the examples above use to build made-up account details:

```python
def details(*, provider: str, name: str, account_id: str = "123456") -> AccountDetails:
    """Build made-up account details."""
    return AccountDetails(provider=provider, account_name=name, account_id=account_id)
```

## 6. Project rules from CLAUDE.md

- Made-up data only; never puzzle text or inputs; never a real token.
- No network: pytest-socket blocks everything except loopback. Use mocks, made-up
  fixtures or a loopback `pytest-httpserver`. Clocks: `time-machine`. Properties:
  `hypothesis`. Mocking: `pytest-mock`.
- The project's own code and tests call framework functions by keyword, every argument
  named; `tests/infrastructure/test_call_sites.py` enforces it.
- Never call `sign_in`, `enter_token` or `refresh_token` from a test; never read
  `aoc-data/accounts.json`; never use `aocd.data`, `get_data()` without a session, or
  `AOC_SESSION`. Use the `fake_owner_of`, `loopback_advent` and fake-driver fixtures.
- Never log, print or commit a token (at most the last four characters).
- Tests of `src/aoc_framework` never import `aoc` or `utils`.

## 7. BDD scenarios

A scenario describes an observable behavior from a spec in the domain's words. It does not
test internals.

Requirements (adopted from `PYTEST.md`):

1. A scenario comes from a spec and says which story or requirement it covers.
2. Domain words only; no function names, no file paths in the steps.
3. Steps are typed and documented functions; the *Then* compares exact values.
4. A scenario is never weakened to pass and never dropped silently.
5. Every new scenario is proven by mutation: break the code, see the scenario fail.

### Layout

- `tests/bdd/<NNN-slug>/` is named like the spec folder under `specs/`; only specs that have
  scenarios get a folder.
- A feature file and its `test_<topic>_bdd.py` sit side by side. The test file has
  `pytestmark = pytest.mark.bdd` and `scenarios("<topic>.feature")`.
- Shared fixtures (the scene, the fake account owner, the loopback site) are defined in
  `tests/support/` and registered by `tests/bdd/conftest.py`; nothing is defined in a BDD
  conftest, and a step module never imports from a conftest.
- **Traceability:** the folder names the spec; every scenario keeps its
  `# Covers: US1-1, FR-002` comment, read against that spec. The tag-and-guard scheme of
  `PYTEST.md` (`@US1.2`, `not_automated.md`) is a candidate for later, not in force.
- File names keep the topic names of today (`token_file_safety.feature`). Names are unique
  within a spec folder.

### Example

`tests/support/bdd_scene.py`:

```python
"""What the steps of one BDD scenario share (used by every folder of tests/bdd)."""

from dataclasses import dataclass

import pytest
from aoc_framework.users.models import AccountDetails


@dataclass
class Scene:
    """What the steps of one scenario share."""

    details: AccountDetails | None = None
    result: str | None = None


@pytest.fixture
def scene() -> Scene:
    """Return an empty scene for one scenario."""
    return Scene()
```

`tests/bdd/conftest.py`:

```python
"""Register the shared fixtures of the BDD scenarios; nothing is defined here."""

from tests.support.bdd_scene import scene

__all__ = ["scene"]
```

`tests/bdd/004-account-identity/derived_names.feature`:

```gherkin
Feature: A local name is derived from the account it stands for
  The name is the provider, a hyphen and the account name folded to lower-case ASCII
  words, with the end of the account id added when needed.

  # Covers: US1-1, FR-002
  Scenario: A GitHub account
    Given an account at "github" named "quillwright" with id "123456"
    When the local name is derived
    Then the local name is "github-quillwright"

  # Covers: US1-2, FR-003
  Scenario: A Google display name becomes words joined by hyphens
    Given an account at "google" named "Jane Q Example" with id "222"
    When the local name is derived
    Then the local name is "google-jane-q-example"
```

`tests/bdd/004-account-identity/test_derived_names_bdd.py`:

```python
pytestmark = pytest.mark.bdd

scenarios("derived_names.feature")


@given(
    parsers.parse('an account at "{provider}" named "{name}" with id "{account_id}"')
)
def given_an_account(scene: Scene, provider: str, name: str, account_id: str) -> None:
    """Record the account the scenario starts from."""
    scene.details = AccountDetails(
        provider=provider, account_name=name, account_id=account_id
    )


@when("the local name is derived")
def when_the_name_is_derived(scene: Scene) -> None:
    """Derive the local name of the recorded account."""
    assert scene.details is not None  # a When step needs the Given before it
    scene.result = derive_name(details=scene.details)


@then(parsers.parse('the local name is "{expected}"'))
def then_the_name_is(scene: Scene, expected: str) -> None:
    """Compare the derived name with the exact expected name."""
    assert scene.result == expected
```

## 8. Behavior files

**Mandatory.** `behavior/` mirrors the code it describes: one Markdown file per source
module, for example `behavior/src/aoc_framework/users/naming.md`. Each public callable has
a table with one row per case: the condition, the inputs, the exact result or error, what
else is observable, the tests that cover it, and a note.

- **Scope:** `src/aoc_framework` (32 modules) and `tools/` (5 modules); plus the non-empty
  package `__init__.py` files if the skill covers them (4 today). **Out of scope:**
  `src/aoc` and `src/utils` (examples, to be removed) and empty `__init__.py` files.
- **Who writes it:** the project skill
  [`extract-python-behavior`](.claude/skills/extract-python-behavior/SKILL.md),
  tracked in git and reviewed like code. It writes only under `behavior/` and never
  deletes a file.
- **The rule:** when work changes a module, run the skill on it after the code is complete,
  then complete the tests; review the diff of its behavior file.
  - A changed row without a changed intent means the code changed behavior.
  - A row with no test is a missing test.
  - A `NEEDS REVIEW` note is never removed silently.
- **BDD stays with it:** a spec scenario that changes behavior changes its behavior-file
  row and its BDD scenario in the same piece of work.
- **Guard** (`tests/infrastructure/test_behavior_files.py`): fails for an in-scope module
  without a behavior file and for a behavior file whose module is gone. While the files
  are being created a legacy list may name the modules still missing; it can only shrink.

## 9. Mocking and logging

- Mock only what you cannot control (network, clock, browser, the environment); never the
  module under test. Prefer a real object with a fake driver over a deep mock.
- Files: `tmp_path`; the data folder: `monkeypatch.setenv` or an explicit argument.
- Logging and messages: a test that handles a token asserts, with `caplog` or
  `capsys`, that only the last four characters appear.
- Time: `time-machine`, never `sleep`.

## 10. Shared test support

What exists today, and where it goes:

| Today | Target |
|---|---|
| `tests/aoc_framework/users/conftest.py` (`fake_owner_of`, `loopback_advent`, fake drivers) | the definitions move to `tests/support/`; the conftest imports and re-exports them |
| `tests/aoc_framework/conftest.py`, `surface.py` | stay; shared parts move to `tests/support/` |
| `tests/repository/conftest.py` (`repository_root`, `built`, the CI reader) | `tests/infrastructure/conftest.py` (one conftest; PYTEST.md has none, but 22 guards share these) |

Why `tests/support/`: conftest scoping stops at the folder, and 26 of the 35 BDD test files
use fixtures defined in a parent conftest under `tests/aoc_framework/`. A fixture used by
more than one tree is defined once in `tests/support/<module>.py`, imported by each
conftest that needs it and listed in `__all__`. Never copy a fixture (DRY).

## 11. Coverage

- 90% branch coverage over `src/aoc_framework` and `tools/`, enforced in pytest and
  pre-commit. `src/aoc` and `src/utils` are excluded from the measurement.
- Every kind of test counts, BDD included. Reports go to `coverage/` (git-ignored).
- A line left out of coverage needs a comment that says why.

## Appendix: mapping of the BDD files

The 35 feature files and the specification folder of each are listed in
[`specs/013-testing-standard/contracts/test-layout.md`](specs/013-testing-standard/contracts/test-layout.md).

## Transition status

Rules of this standard that the suite does not enforce yet. Each row names the branch of
feature 013 that enforces it; the state is `planned`, `in progress` or `enforced`. A row is
removed when its branch merges, and the table is deleted at the close-out.

| Rule | Enforced by | State |
|------|-------------|-------|
| Coverage over `src/aoc_framework` and `tools/` only; the `aoc` and `utils` tests removed | B002 | planned |
| Marks `infrastructure`, `slow`, `debug`, `flaky`; `--run-debug` and `--run-all` | B003 | planned |
| Style guard (docstring, labels) with its legacy list; per-package Ruff lines | B004 | planned |
| `tests/infrastructure/` replaces `tests/repository` and `tests/infra` | B005 | planned |
| `tests/support/` for shared fixtures, steps and isolation | B006 | planned |
| `tests/bdd/<NNN-slug>/` replaces the module `bdd/` folders | B007 | planned |
| Retrofit of every test and step to the style, package by package | B008 to B016 | planned |
| Behavior-file guard and its legacy list | B017 | planned |
| Behavior files for every in-scope module | B018 to B020 | planned |
| Strict guards; no legacy list, no transition note | B021 | planned |
