# Python coding standard

How Python is written in this repository: supported versions, call formatting, type hints,
docstrings, module and class layout. It is for a developer opening the code for the first
time and for Claude loading it before it writes or changes any Python. [CLAUDE.md](CLAUDE.md)
keeps the short always-on version and links here; the binding principles are in the
[constitution](.specify/memory/constitution.md), which wins if the two ever differ. The
testing standard is [PYTEST.md](PYTEST.md); the logging standard is
[LOGGING.md](LOGGING.md).

The standard applies to `src/aoc_framework`, `tools` and `tests`. The repository holds no
puzzle solutions or helpers; they live in their own repository and use the published
package.

## Contents

1. [Quick start and the rules most likely to be broken](#1-quick-start-and-the-rules-most-likely-to-be-broken)
2. [Supported Python versions](#2-supported-python-versions)
3. [Call formatting](#3-call-formatting)
4. [Type hints](#4-type-hints)
5. [Docstrings](#5-docstrings)
6. [Module layout and import sections](#6-module-layout-and-import-sections)
7. [Class layout](#7-class-layout)
8. [Errors and assert](#8-errors-and-assert)
9. [Files, line length and formatting](#9-files-line-length-and-formatting)
10. [Tests are code](#10-tests-are-code)

## 1. Quick start and the rules most likely to be broken

```bash
ruff check .                  # lint: select = ["ALL"] plus a minimal justified ignore list
ruff format .                 # format: 88 columns, double quotes, magic trailing comma
pyrefly check                 # type check (secondary checker)
uv run pytest                 # tests, coverage gate 90% (see PYTEST.md)
```

Ruff and Pyrefly come from the global install; they are not project dependencies. The
pre-commit hooks (`ruff check --fix`, `ruff format`, `pyrefly check` and `pytest`) run on the
development version, 3.15, only; the other two versions are checked by the command of
section 2 and by the CI matrix.

| Rule | Why | Enforced by |
|---|---|---|
| **Calls of `aoc_framework` name every argument** (keyword calls) | A call reads the same however a signature changes | `tests/infrastructure/test_call_sites.py` |
| **Modern type hints** (`list[str]`, `dict[str, int]`, `str \| None`); every parameter and return annotated, tests and fixtures included | One style; both checkers can verify all of it | Ruff `ANN`, `UP`; Pyrefly |
| **Google-style docstrings** on every module, class and function | The same shape everywhere | Ruff `D` (convention `google`) |
| **Code that runs on every supported version** (3.13, 3.14, 3.15) | The package is installed by others | the CI matrix of section 2; `tests/infrastructure/test_newer_syntax.py` (guard G-0) |
| **Three commented import sections** in every module | The same place to look in every file | `tests/infrastructure/test_import_sections.py` (guard G-1) |
| **Class members in a fixed order with section comments** (production code) | The same place to look in every class | `tests/infrastructure/test_class_layout.py` (guard G-2) |
| **No `assert` for invariants in production code**: raise an explicit exception | It survives `python -O` | Ruff `S101` (ignored in tests only) |
| **88 columns, double quotes, UTF-8 without BOM** | One format, no diff noise | `ruff format`, Ruff `E501` |
| **Never log or print a token** | Tokens are credentials | `LOGGING.md`; `tests/infrastructure/test_library_logging.py` (guard L-3) |

## 2. Supported Python versions

The package and everything in the repository run on **Python 3.13, 3.14 and 3.15**
(`requires-python = ">=3.13"`). The default development version is 3.15; the other two are
tested the same way. While 3.13 is supported:

- **No `lazy from x import y` or `lazy import x`** (3.15 only, PEP 810). A type-only import
  goes under `if TYPE_CHECKING:`; any other import is an ordinary import. Pytest-bdd evaluates
  the annotations of a step and of a fixture it reads, so those imports stay real imports
  (`PYTEST.md` section 7).
- **Parenthesize the exception tuple**: `except (OSError, DamagedTokenFileError):`. The form
  `except OSError, DamagedTokenFileError:` is 3.14 and later (PEP 758); `ruff format` with
  `target-version = "py313"` writes the parentheses.
- **No library API newer than 3.13** (for example `annotationlib`, `string.templatelib`,
  `compression`, `concurrent.interpreters`, `Path.copy`, `Path.move`, `functools.Placeholder`,
  `uuid.uuid7`, argparse `suggest_on_error`).
- **Forward references in annotations**: 3.14 evaluates annotations lazily (PEP 649/749), so
  on 3.13 an annotation that names a class defined later, or the class being defined, fails
  when the module loads. A module with an `if TYPE_CHECKING:` block, or with such a forward
  reference, starts with `from __future__ import annotations`, placed before the import
  sections (Ruff then removes the quotes, `UP037`). Pytest-bdd and the call-site guard still
  resolve those annotations.

```python
# Good: runs on 3.13, 3.14 and 3.15
try:
    written = JsonStore.read(self)
except (OSError, DamagedTokenFileError):
    self.path.unlink(missing_ok=True)

# Bad: 3.14 and later only (PEP 758)
try:
    written = JsonStore.read(self)
except OSError, DamagedTokenFileError:
    self.path.unlink(missing_ok=True)
```

**Interpreters.** The extra interpreters are installed by uv into the git-ignored
project-root folder `python/`, never into the per-user folder, and each version has its own
environment there, so the default `.venv` on 3.15 is untouched:

```bash
uv python install 3.13 3.14 3.15 --install-dir python
for V in 3.13 3.14 3.15; do
  uv venv --clear --python python/cpython-$V-linux-x86_64-gnu/bin/python$V python/venv-$V
  UV_PROJECT_ENVIRONMENT=$PWD/python/venv-$V uv sync --python $PWD/python/venv-$V/bin/python --locked --no-install-project
done
```

(uv also links `python3.13` and `python3.14` into `~/.local/bin`; the flag `--no-bin` skips
that.) A command selects its interpreter by the explicit path `python/venv-<V>/bin/python`
(or `UV_PYTHON_INSTALL_DIR=python uv python find <V>`), because `UV_PYTHON=<V>` can also
resolve to a global interpreter of the same minor version.

**The check of one version.** Ruff runs once, at the checked-in target `py313`: at `py314`
and `py315` `ruff format` would rewrite `except (A, B):` into the form that only 3.14 and later
parse. Everything else runs for each version, `V` being `3.13`, `3.14` or `3.15` and `N` the
same without the dot:

```bash
ruff check . && ruff format --check .          # once, at the target py313
V=3.14; N=314
python/venv-$V/bin/python -c "import sys; assert sys.version_info[:2] == (3, ${V#3.})"
pyrefly check --python-interpreter-path python/venv-$V/bin/python --python-version $V
COVERAGE_FILE=coverage/py$N/.coverage python/venv-$V/bin/python -m pytest \
  --cov-report=html:coverage/py$N/html --cov-report=xml:coverage/py$N/coverage.xml \
  -p no:cacheprovider
```

Coverage reports go to an independent folder per version (`coverage/py313/`,
`coverage/py314/`, `coverage/py315/`, each with `html/`, `coverage.xml` and its data file), so
runs never overwrite each other; a repeated `--cov-report` and `COVERAGE_FILE` replace the
settings in `addopts`. The 90% gate is never lowered. CI runs `lint` (Pyrefly in every entry,
Ruff in the 3.15 entry only) and `test` once per version; `publish` runs once.

**Enforced by:** the CI matrix itself (a `SyntaxError` on 3.13 fails collection) and
`tests/infrastructure/test_newer_syntax.py` (guard G-0), a token scan that reports `lazy`
imports, unparenthesized `except` tuples and a missing future import in `src`, `tools` and
`tests` before the matrix runs.

## 3. Call formatting

Calls of functions and methods of `aoc_framework`, in the project's own code and tests, name
every argument (Principle VI); the guard `tests/infrastructure/test_call_sites.py` checks
imported names and constructors strictly and method names by a documented name heuristic.
Parameters of the framework are positional-or-keyword (no bare `*`, no `kw_only`), so outside
callers may pass arguments by position in the documented order. Calls to the standard library
and to other libraries follow their own conventions.

`ruff format` wraps a call that does not fit, one argument per line with a trailing comma; a
trailing comma keeps it wrapped.

```python
# Good
return AccountsFile(directory=directory, lock=lock)
entries = build_entries(tokens=tokens, records=records)

# Bad
return AccountsFile(directory, lock)
```

**Enforced by:** `tests/infrastructure/test_call_sites.py`; Ruff `FBT` and `PLR0917` are
ignored for `src/aoc_framework` only, for that reason.

## 4. Type hints

Annotate every parameter and every return value, including tests and fixtures (Ruff `ANN`).
Use the built-in generics and `|`; never `typing.List`, `Dict`, `Optional` or `Union`. Use a
`type` statement for an alias.

```python
type Which = Callable[[str], str | None]


def mask_token(token: str) -> str:
    """Return the safe, short form of a token."""
```

- Imports used only in annotations go under `if TYPE_CHECKING:` (Ruff `TC001` to `TC003`),
  except in a pytest-bdd step module or a fixture module that reads them at run time
  (`tests/support/steps`, `bdd_world.py`, where `pyproject.toml` ignores those rules).
- Pyrefly (`pyrefly check`, configured in `pyproject.toml` with `python-version`) is the type
  checker; the CI `lint` job runs it for each supported version.
- A `# type: ignore` or `# pyrefly: ignore` needs a reason in the same comment.

## 5. Docstrings

Every module, class, method and function has a docstring in **Google style** (Principle VI,
Ruff `D` with `convention = "google"`; `D203` and `D213` are ignored because they conflict
with `D211` and `D212`). The summary line is one imperative sentence ending in a period. Add
`Args:`, `Returns:` and `Raises:` sections where the signature does not say it all.

```python
def mask_text(text: str, tokens: Iterable[str]) -> str:
    """Replace every occurrence of each token in ``text`` with its masked form.

    Args:
        text: The text that may contain tokens.
        tokens: The tokens to hide; empty strings are ignored.

    Returns:
        The text with every token masked. Longer tokens are replaced first, so a
        token that is a prefix of another is never left partly visible.
    """
```

- A module docstring says what the module is for and what it exports.
- A class docstring says what the class is and what it holds; its `__init__` has its own
  docstring with `Args:`.
- A test docstring says what the test shows (see `PYTEST.md` section 5).

**Enforced by:** Ruff `D` (the sections and the summary line); whether a `Raises:` section
is complete is checked by review and by the audits of the specification.

## 6. Module layout and import sections

A module is laid out in this order: docstring, `from __future__ import annotations` where
section 2 asks for it, the three import sections, constants, code.

The three sections are separated by a blank line and each starts with its own comment; an empty
section keeps its comment and says `# None` (Ruff `ERA001` rejects the form `# (None)`):

```python
"""Local storage for user tokens and recorded account details."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, cast

# Third-party packages
# None
# Local application
from aoc_framework.users.accounts import AccountsFile, Entry, account_of
from aoc_framework.users.errors import AccountMismatchError, UnknownUserError

if TYPE_CHECKING:
    from pathlib import Path
```

- **Standard libraries** are the standard library, **Third-party packages** are installed
  distributions (`aocd`, `urllib3`, and in tests `pytest`), **Local application** is
  `aoc_framework` and `tools`. Ruff isort (`I`) orders the imports inside a section and does
  not write or check the comments.
- `if TYPE_CHECKING:` blocks come directly after the last section, with their imports in the
  same three groups.
- **One exception, imposed by the tool.** When a module has standard-library and local imports
  but an empty third-party section, Ruff `I001` removes the blank line after `# None`, so
  `# Third-party packages`, `# None` and `# Local application` sit on consecutive lines (as in
  the example). Accept Ruff's output there.
- **Modules with no imports.** A module with no imports at all (including an empty
  `__init__.py`) has no sections. A module whose only imports are inside functions has the
  three sections, each saying `# None`.
- Constants (`NAME = value`, upper case) come after the imports and before any function or
  class.

**Enforced by:** `tests/infrastructure/test_import_sections.py` (guard G-1), which parses every
`src`, `tools` and `tests` file and reports a missing or misordered section comment, an empty
section without `# None`, or an import under the wrong comment.

## 7. Class layout

In **production code** (`src/aoc_framework` and `tools/`), a class with members is laid out in
five sections in this order, each introduced by a comment and each alphabetized by name:

1. `# Initialization`: class attributes first, then `__init__`.
2. `# Public methods`.
3. `# Properties`: every `@property` getter with its `@x.setter` and `@x.deleter`, an
   independent section between the public and the private methods, alphabetized by property
   name (a getter stays directly above its setter).
4. `# Private methods`: names that start with an underscore, including static and class
   methods.
5. `# Dunder methods`: `__repr__`, `__reduce__` and the others.

```python
class _AccountsView:
    """What the two views share: the combined file and the shared lock."""

    # Initialization
    def __init__(self, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the view; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        self._file = AccountsFile(directory=directory, lock=lock)

    # Public methods
    def locked(self) -> contextlib.AbstractContextManager[None]:
        """Hold the shared exclusive lock for a read-modify-write."""
        return self._file.locked()

    # Properties
    @property
    def directory(self) -> Path:
        """The private data folder."""
        return self._file.directory

    @property
    def path(self) -> Path:
        """The combined file this view reads and writes."""
        return self._file.path

    # Dunder methods
    def __repr__(self) -> str:
        """Show where the view lives, never what it contains."""
        return f"{type(self).__name__}(path={str(self.path)!r})"
```

- **Dataclasses and exception classes follow the same rule** when they define any custom
  method, property or dunder (a method that `@dataclass` or the base class does not generate).
  A class that holds only fields or a docstring has nothing to order and needs no section
  comment.
- A section that has no member is omitted; the comments that exist keep the order above.
- **Test classes are exempt**: `tests/` classes group tests and fixtures in whatever order
  reads best.
- A class with a single section needs only that section's comment.

**Enforced by:** `tests/infrastructure/test_class_layout.py` (guard G-2), an AST and token
scan of `src/aoc_framework` and `tools/`: section comments present and in order, each member in
the section its kind belongs to, names alphabetized within a section.

## 8. Errors and assert

- **Raise explicit exceptions**, never `assert`, for invariants and checks in production code:
  an `assert` is removed by `python -O`. Tests use `assert` (Ruff `S101` is ignored under
  `tests/`).
- Errors of the framework derive from `UserError` (`aoc_framework.users.errors`); each one
  states what happened, which user, and the fix, and shows a token only in its masked form.
- Catch the narrowest exception that can happen and name every one in a tuple in parentheses
  (section 2). Never use a bare `except:` (Ruff `E722`) or swallow an error without a log
  entry or a reason in a comment.
- A message, a log entry or a string that is shown never contains a token (`LOGGING.md`,
  `aoc_framework.users.redaction.mask_token`).

**Enforced by:** Ruff `S101`, `E722`, `BLE001` and `TRY`.

## 9. Files, line length and formatting

- Plain **UTF-8**, no BOM.
- **PEP 8** through `ruff format`: **88** columns, double quotes, a magic trailing comma keeps
  a collection or a call wrapped.
- Ruff runs with `select = ["ALL"]` plus a minimal justified ignore list in `pyproject.toml`;
  keep it that way (a new ignore needs a comment saying why, and a `# noqa` or `# type:
  ignore` in code needs its reason in the same comment).
- Add a short comment for complex code: it says why, not what. The labelled `# Arrange`,
  `# Act` and `# Assert` comments of a test, and the import-section and class-layout comments
  of sections 6 and 7, are the exceptions (`PYTEST.md`, Principle VI).
- DRY: shared logic goes in `src/aoc_framework` (site and aocd support) and is never copied
  across modules.
- Repository tools in `tools/` use only the standard library and are held to the same
  standard.

**Enforced by:** `ruff format`, Ruff `E501` and `RUF100` (a `# noqa` that no longer
silences anything); the reason in a `# noqa` or `# type: ignore` comment is checked by
review and by the audits of the specification.

## 10. Tests are code

These rules apply to test code as they apply to production code: keyword calls of
`aoc_framework`, annotations on every parameter and return (fixtures included), Google
docstrings, the import sections of section 6, and code that runs on every supported version.
Only two sections differ: the class layout of section 7 does not apply to test classes, and
tests may use `assert`. `PYTEST.md` adds what is specific to tests (layout, marks, labelled
comments, BDD, behavior files, coverage); `LOGGING.md` says how a test handles logging.

**Enforced by:** `tests/infrastructure/test_test_style.py` and the guards of sections 2, 3
and 6.
