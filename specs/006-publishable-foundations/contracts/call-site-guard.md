# Contract: the call-site guard

A test (`tests/repository/unit/test_call_sites.py`, scanner `callsites.py`, excluded names `excluded_names.py`) that parses every `.py` file under `src/`, `tests/` and `tools/` and fails on a positional argument in a call to the framework. It never imports the code and reads `REPOSITORY_ROOT` (default the repository) so that a mutation run can aim it at a copy.

## Collected from `src/aoc_framework` (by AST)

| Set | Content |
|-----|---------|
| `FUNCTIONS` | names of module-level functions |
| `CLASSES` | names of classes (a call to one is a constructor) |
| `METHODS` | names of functions defined in a class body, dunder methods excluded |

## Rules

| ID | Rule | Message |
|----|------|---------|
| C1 | A call with a positional argument (including `*args`) whose callee is a function of `FUNCTIONS`, reached as a name imported from `aoc_framework` (also `import ... as`), as `module.name` of an imported `aoc_framework` module, or as a module-level name of the same framework file | `<file>:<line>: positional argument in call to <callee> (rule C1)` |
| C2 | The same for a class of `CLASSES` (a constructor) | `<file>:<line>: positional argument in call to constructor <callee> (rule C2)` |
| C3 | The same for an attribute call `obj.method(...)` where `method` is in `METHODS` and not in `EXCLUDED_NAMES` | `<file>:<line>: positional argument in call to method <method> (rule C3)` |

- There is no allow-list for framework calls, even for a function with one parameter.
- Not flagged: calls to the standard library, to aocd and to the test tools; decorators and `super().__init__(...)` of exception classes (dunder names are not collected); keyword calls.

## Excluded names

`EXCLUDED_NAMES` is a typed tuple of `(name, reason)` in one file: method names that the framework defines and that the standard library, aocd or the test tools also define, so that a name match alone would be a false alarm. First candidates (final list fixed when the guard first runs on the real tree): `get`, `read`, `write`, `open`, `close`, `quit`, `add`, `remove`, `update`, `reset`. A test fails on a stale entry (a name the framework no longer defines) and on an entry without a reason.

## Mutation set (scratch driver, not committed)

Planted in a copy of the real tree: a positional call of each kind (C1 imported function, C1 `module.name`, C2 constructor, C3 method) in `src/aoc`, `src/utils`, `src/aoc_framework`, `tests` and `tools`; a `*args` call; and a call to each excluded name with a positional argument. Each of the first group must fail with the matching rule; the excluded names must not.

## Companion guards (same slice)

- Signature guard: no `*` marker in any `def` and no `kw_only=True` in any dataclass under `src/aoc_framework` (source scan; message `<file>:<line>: keyword-only marker (FR-001)`).
- Tooling guard: the framework imports nothing from `tools` (rule B1 of feature 005 gains `tools`), and `tools` does not appear in the built wheel or sdist.
