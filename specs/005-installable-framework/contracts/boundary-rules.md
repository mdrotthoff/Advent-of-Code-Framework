# Contract: boundary rules and guard messages

## Rules checked on `src/aoc_framework`

| ID | Rule | Message (file, line and rule are always named) |
|----|------|------------------------------------------------|
| B1 | No import of `aoc` or `utils`, at any depth or under `TYPE_CHECKING` | `<file>:<line>: forbidden import of <name> (rule B1)` |
| B2 | A relative import must not leave the `aoc_framework` package | `<file>:<line>: relative import leaves the package (rule B2)` |
| B3 | A third-party import must be on the allow-list | `<file>:<line>: third-party import <name> is not on the allow-list (rule B3)` |
| B4 | A dynamic import only at a listed site, with `aoc_framework.` targets | `<file>:<line>: dynamic import not allowed here / target <t> (rule B4)` |
| B5 | The string `pyproject.toml` only in the listed module | `<file>:<line>: new read outside the tree (rule B5)` |
| B6 | Every third-party import is backed by a declared dependency | `<name> is imported but not declared in [project].dependencies (rule B6)` |

## Rules checked on `tests/aoc_framework`

| ID | Rule | Message |
|----|------|---------|
| T1 | No import of `aoc` or `utils` | `<file>:<line>: test imports <name> (rule T1)` |
| T2 | Fresh-process or project-file-copying tests are on the documented exception list | `<file>: not on the exception list (rule T2)` |

## Fresh-process check (integration)

A copy of `src/aoc_framework` alone (no project file, no `aoc`, no `utils`) imports in a fresh process and runs the shared scenario; the same scenario runs from the unpacked wheel; the outputs are equal.

## Allow-lists

One typed file, `tests/aoc_framework/self_contained/allowlists.py`. The README's "Framework boundary" section points to it.

## Planted violations (mutation set, at least eight)

forbidden import at top level, in a function, under `TYPE_CHECKING`; leaving relative import; undeclared third-party library; dynamic import to a non-framework target; dynamic import at an unlisted site; new `pyproject.toml` read; a test importing `utils`; an undeclared dependency (B6). Each must fail with the matching rule.
