# Contract: boundary rules and guard messages

## Rules checked on `src/aoc_framework`

| ID | Rule | Message (file, line and rule are always named) |
|----|------|------------------------------------------------|
| B1 | No import of `aoc` or `utils`, at any depth or under `TYPE_CHECKING` | `<file>:<line>: forbidden import of <name> (rule B1)` |
| B2 | A relative import must not leave the `aoc_framework` package | `<file>:<line>: relative import leaves the package (rule B2)` |
| B3 | A third-party import must be on the allow-list | `<file>:<line>: third-party import <name> is not on the allow-list (rule B3)` |
| B4 | A dynamic import only at a listed site, with `aoc_framework.` targets | `<file>:<line>: dynamic import not allowed here / target <t> (rule B4)` |
| B5 | The string `pyproject.toml` and home or system paths (`Path.home`, `expanduser`, `/etc`, `/usr`) only in the listed modules (the project file is looked for and its project name checked; the browser probe (`Path.home()`, `/snap`, `/usr/lib/snapd/snapd`) is allowed only in `users/browser.py` and `users/plain_browser.py`) | `<file>:<line>: new reference outside the tree (rule B5)` |
| B6 | Every third-party import is backed by a declared dependency (checked in `tests/repository`, from C5) | `<file>:<line>: <name> is imported but not declared in [project].dependencies (rule B6)` |
| V1 | The package, project file and `uv.lock` versions are equal (checked in `tests/repository`, from C5) | `V1: _about.py=<a>, pyproject.toml=<b>, uv.lock=<c>` |

## Rules checked on `tests/aoc_framework`

| ID | Rule | Message |
|----|------|---------|
| T1 | No import of `aoc` or `utils` | `<file>:<line>: test imports <name> (rule T1)` |
| T2 | A test whose **code** (not docstrings) contains `subprocess`, `sys.executable` or the string `pyproject.toml` is on the documented exception list | `<file>:<line>: fresh-process or project-file test not on the exception list (rule T2)` |

## Fresh-process check (integration)

A copy of `src/aoc_framework` alone (no project file, no `aoc`, no `utils`) imports in a fresh process (import-only test T013 in `tests/aoc_framework/package/integration`, committed in C4) started with `-S` and an explicit `PYTHONPATH` (so the editable install's `.pth` is not applied) with no data-folder variable set, and runs the shared scenario in `tests/repository`; the same scenario runs from the unpacked wheel; the outputs are equal, `aoc_framework.__file__` lies inside the copy or the wheel, and `aoc` and `utils` cannot be found.

## Allow-lists

One typed file, `tests/aoc_framework/package/allowlists.py`. The README's "Framework boundary" section points to it.

## Planted violations (mutation set)

In C2, eight kinds: forbidden import at top level, in a function, under `TYPE_CHECKING`; leaving relative import; undeclared third-party library; dynamic import to a non-framework target (also aliased) or at an unlisted site; a new reference to `pyproject.toml` or a home or system path; a test importing `utils`; a fresh-process test missing from the exception list. B6 (an undeclared dependency) is added to the mutation run in C5. Each must fail with the matching rule.
