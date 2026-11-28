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

- There is no allow-list for framework calls, even for a function with one parameter. C1 and C2 are strict and have no exclusions; C3 is a **name heuristic** (a scan cannot know an object's type), documented as such.
- Calls the framework makes to itself and the project's own code are all keyword calls: the real tree has 60 positional calls to framework names today (found on 2026-11-27, in 18 files) and the same commit fixes them. A class that derives from a standard-library type and cannot take keywords (`PrivatePath`, a `pathlib.Path` subclass) is constructed through a keyword factory function (`private_path(path=...)`), and an enum lookup is written `SubmitKind(value=reply)`; there is no exemption for either. The one place that still makes a deliberate positional call (the `private_path` factory body, and the tests that prove positional calls work) writes it through a **local alias with a short comment** (`build = PrivatePath` then `build(path)`; `factory = CacheLayout` then `factory(ROOT, "1")`); this is the one documented form, there is no allow-list, and the guard does not follow aliases, `functools.partial` or `getattr` (its known limit).
- Not flagged: calls to the standard library, to aocd and to the test tools; decorators and `super().__init__(...)` of exception classes (dunder names are not collected); keyword calls.

## Excluded names

`EXCLUDED_NAMES` is a typed tuple of `(name, reason)` in one file: method names that the framework defines and that the standard library, aocd or the test tools also define, so that a name match alone would be a false alarm. The list is derived by running the guard on the real tree and keeping only the names that cause false hits (a scan with ten hand-picked candidates still gave 485 hits, from names such as `parse`, `write_text`, `register`, `replace`, `get_cookie`, `filter` and `from_record`; four of the ten candidates, `close`, `open`, `reset` and `update`, are not framework methods and were dropped). A test fails on a stale entry (a name the framework no longer defines) and on an entry without a reason. **Limitation (accepted)**: an excluded name also exempts a framework method of the same name, so such a method is not guarded; rules C1 and C2 and review cover it.

## Mutation set (scratch driver, not committed)

Planted in a copy of the real tree: a positional call of each kind (C1 imported function, C1 `module.name`, C2 constructor, C3 method) in `src/aoc`, `src/utils`, `src/aoc_framework`, `tests` and `tools`; a `*args` call; and a call to each excluded name with a positional argument. Each of the first group must fail with the matching rule; the excluded names must not.

## Companion guards (the signature guard in C4, the tooling guard in C7)

- Signature guard: no `*` marker in any `def`, lambda or nested `def` and no `kw_only=True` in any dataclass under `src/aoc_framework` (source scan; message `<file>:<line>: keyword-only marker (FR-001)`).
- Tooling guard: the framework imports nothing from `tools` (rule B1 of feature 005 gains `tools`), and `tools` does not appear in the built wheel or sdist.
