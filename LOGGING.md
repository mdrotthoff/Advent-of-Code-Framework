# Logging standard

How `aoc_framework` logs: which module creates which logger, which level an event belongs at,
what is never logged, and how an application or script turns the logs on. This repository is
**a library that other Python applications import**, so the rules are those of a library: it
emits records and never decides where they go. It is for a developer adding a log call and for
Claude loading it for that work. [CLAUDE.md](CLAUDE.md) links here, the Python rules are in
[PYTHON.md](PYTHON.md), and how tests handle logging is in [PYTEST.md](PYTEST.md) (section 9).

## Contents

1. [Who logs what](#1-who-logs-what)
2. [Rules for every log call](#2-rules-for-every-log-call)
3. [What library code must not do](#3-what-library-code-must-not-do)
4. [Levels](#4-levels)
5. [Secrets never reach a log](#5-secrets-never-reach-a-log)
6. [Warnings and logging](#6-warnings-and-logging)
7. [How to turn the logs on](#7-how-to-turn-the-logs-on)
8. [Tests](#8-tests)

## 1. Who logs what

`aoc_framework` is installed by other programs. It **emits records** and never decides where
they go: the application (or the owner's own script) chooses handlers, level and format.
Nothing the library does may print, open a log file, or change the host program's logging
setup. The log is for troubleshooting; the library keeps no audit trail and has no operation
ids.

An application or script that uses the library (such as the owner's puzzle solutions, which
live in their own repository) is not library code: it configures logging (section 7).

The rules of sections 2 and 3 apply to `src/aoc_framework`. The scripts in `tools/` are not
library code: they print their own output and do not configure logging either. Section 5
applies to both trees.

## 2. Rules for every log call

- **One logger per module**, named `logger`, created at the top of the module, and only that
  logger is used in it:

  ```python
  import logging

  logger = logging.getLogger(__name__)
  ```

  Every name therefore sits under `aoc_framework.` (for example `aoc_framework.cache.puzzle`),
  so an application can switch all of the library's logs on or off as one tree. **The logger
  names are part of the public interface**: renaming or moving a module renames its logger,
  and the change-log says so. A module logs through its own `logger`, never through the
  `logging` module itself (that is the root logger).
- **Pass arguments, never a formatted string:** `logger.debug("cache hit %s", path)`, never an
  f-string, `str.format` or `%` operator inside the call (Ruff `G` rules). The text is built
  only when a handler wants it.
- **Never `print` for diagnostics** (Ruff `T201`). A library prints nothing. Two kinds of
  output are not diagnostics and are allowed: the text that the scripts in `tools/` print as
  their result, and the one documented exception below.
- **Log an exception with `logger.exception(...)`** (or `exc_info=True`) only where the library
  handles the exception and carries on. An error it cannot handle is **raised** (the taxonomy
  of `aoc_framework.users.errors`), not logged and swallowed, and a raised error is not also
  logged.
- **Name things, never values:** a path, a year, a day and a user name are fine; a token, a
  cookie, the text of a puzzle or an input is never logged (section 5).

**The one documented exception: the sign-in prompt.** The explicit, interactive sign-in
(`sign_in()` in `aoc_framework.users`, with `aoc_framework/users/acquire.py` and
`aoc_framework/users/plain_browser.py`) writes the instructions it gives the person at the
keyboard to `sys.stderr` (for example that a browser window is opening, and the closing
"Signed in" line). That is the prompt of a program that asks a question, not a diagnostic, and
the call is never made from tests, CI or background code. It shows no token. Any other output
from the library is a violation.

**Enforced by:** `tests/infrastructure/test_library_logging.py` (guard L-2: one module logger
named `logger`, created with `getLogger(__name__)`, no logging through the root logger) and
Ruff `G` and `T201`.

## 3. What library code must not do

Code under `src/aoc_framework` never:

- adds a handler other than a `NullHandler`, sets a level, calls `logging.basicConfig`,
  disables logging (`logging.disable`) or captures warnings (`logging.captureWarnings`);
- configures the root logger or any logger it does not own (the one narrow exception is the
  token filter of section 5);
- raises or lowers the level of another library's logger.

The package adds one `NullHandler` to its top-level logger, in `aoc_framework/__init__.py`, so
an application that has not configured logging sees nothing, and Python's last-resort handler
never prints the library's records:

```python
logging.getLogger("aoc_framework").addHandler(logging.NullHandler())
```

**Enforced by:** `tests/infrastructure/test_library_logging.py` (guard L-1: no `addHandler`,
`setLevel`, `basicConfig` or `logging.disable` call and no handler class constructed, except
that one `NullHandler`; `captureWarnings` is not scanned and is held by review), and
`tests/aoc_framework/_about/integration/test_package_logging_silent.py` (importing the package
with nothing configured emits no output and no "no handlers" warning).

**The module `users/redaction.py` is the one place that names loggers it does not own.** It
attaches the token filter to the loggers of `aocd` (section 5), so guard L-2 lets it call
`getLogger` with those names (the allow-list `LOGGER_NAME_ALLOWED` of the guard); it does not
log, and guard L-1 allows adding a filter, never a handler or a level. No other module may
name a logger but its own.

## 4. Levels

| Level | What belongs there |
|---|---|
| DEBUG | Internal steps and decisions that help someone who investigates: a cache hit or miss, a browser that did not close cleanly |
| INFO | Used sparingly: a state change the caller would want to see in a normal run (a cache that was refreshed, an account that was repaired) |
| WARNING | A problem the library recovered from and the caller may not otherwise see: a damaged cache or settings file that was ignored or replaced, a file that could not be created so the old files are used |
| ERROR | The library logs and still returns normally after a failure that matters to the caller (none today) |
| CRITICAL | Not used by a library |

A message states what happened and which file or user it concerns, never a value read from a
file.

**The WARNING calls were reviewed once, with the owner, call by call.** Each reports that the
library fell back to a default or ignored unusable user data (a damaged `config.json`, an
unusable setting, a damaged cache or example file, the accounts file that could not be created
from the old files), which an application should be able to see. Two (the damaged cache file
that is deleted and fetched again, and the example finder that failed so the caller gets no
examples) were decided one by one. No level changed. The record, with every call and its
reason, is in `specs/014-python-standards/audit-baseline.md`; a new WARNING call is judged the
same way and added there.

## 5. Secrets never reach a log

A token is a credential: it is never logged, printed, or put in an exception message in full.

- Show at most the last four characters, through `aoc_framework.users.redaction.mask_token`
  (`"...cdef"`); `mask_text` masks every known token in a text.
- The upstream `aocd` library logs raw tokens, so the framework attaches a filter,
  `TOKEN_FILTER`, to the `aocd` logger and each `aocd.*` logger (`attach_to_aocd_loggers`),
  and registers a token with `TOKEN_FILTER.register` before aocd can log it. The filter
  rewrites a record's message and arguments and lets the record through. This is the one
  deliberate exception to "a library touches no logger it does not own", and it is narrow: a
  filter, never a handler or a level.
- The filter is the last line of defence, not a licence: never log a token on purpose.

**What guard L-3 treats as formatting a token:** an argument of a log call (in `src` and
`tools`) that is an identifier or attribute whose name contains `token`, `session`, `cookie`,
`secret` or `password`, in any case, unless the name ends in `_count`, `_file` or `_path` or
the argument is a call of `mask_token` or `mask_text`.

**Enforced by:** `tests/aoc_framework/users/redaction/unit/test_redaction.py` and
`tests/infrastructure/test_library_logging.py` (guard L-3).

## 6. Warnings and logging

Use the standard `warnings` module for a problem **the caller must fix**: a deprecated function
or a call that is misused. Give it the category (`DeprecationWarning`, `UserWarning`) and
`stacklevel=2` so the warning points at the caller's line:

```python
warnings.warn("use get_user(name=...)", DeprecationWarning, stacklevel=2)
```

Use logging for events of the library's own work (a cache that was repaired). Do not do both
for one event. The library does not change how warnings are shown (`captureWarnings` is not
used, section 3).

## 7. How to turn the logs on

The library's records go nowhere until the program that imports it attaches a handler.

**An application** gets everything the library says at DEBUG with a few lines at start-up:

```python
import logging

logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s %(message)s")
logging.getLogger("aoc_framework").setLevel(logging.DEBUG)
```

Only `aoc_framework` is switched to DEBUG; the program's other loggers keep their level. Use
`logging.getLogger("aoc_framework.cache")` to switch on one part (the cache, the site, the
users).

**A script or application that uses the library** (for example the owner's solution
repository) may configure logging; the library never does. How to see what the framework does
for one run:

1. Put the lines above at the top of the script, or in a small module the script imports first
   (the order matters: configure logging before the first `aoc_framework` call).
2. For a file instead of the terminal, add a handler:
   `logging.basicConfig(filename="local/run.log", level=logging.WARNING)`; keep the file under
   the git-ignored `local/` folder and never commit it.
3. To see DEBUG for one run only, set the level from the environment instead of editing the
   script: `level = os.environ.get("AOC_LOG_LEVEL", "WARNING")` and
   `logging.getLogger("aoc_framework").setLevel(level)`, then start the script the way you
   normally do with the variable set (for a script that is
   `AOC_LOG_LEVEL=DEBUG uv run python <script>.py`; a module that only defines functions has no
   `__main__`, so the lines go into whatever small runner calls it). `AOC_LOG_LEVEL` is a
   convention of this how-to, not a setting of the library.
4. Never log a token or the puzzle text from a script either (section 5).

**A worked example** is the recipe of the user acceptance record
(`docs/user-acceptance-testing.md`, "logging setup"): it writes a small module into the
git-ignored `local/` folder that sends the root logger at DEBUG to a file and a console handler
at INFO.

## 8. Tests

Tests are never used by an application, so they are **exempt from sections 2 and 3**: a test
may use `caplog` and `caplog.set_level`, add a handler or a filter to the `aoc_framework` logger
or the root logger, call `logging.disable`, and change levels. A test must leave no global
state behind: tests run in parallel and in random order, so a handler added by hand is removed
in the same test (`caplog` is restored by pytest). A test that handles a token asserts with
`caplog` or `capsys` that only the last four characters appear (`PYTEST.md`, section 9).
