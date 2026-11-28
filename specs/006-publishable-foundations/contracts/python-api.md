# Contract: Python interface changes

Only what changes against features 001 to 005. Every function keeps its name, its parameters and their order; only the keyword-only marking goes. The parameter order of every public function is the order of its signature, documented in its docstring's Args section and pinned by one table per package, a constant in the pin test of `tests/aoc_framework/users/public_api/unit/`, `tests/aoc_framework/site/package/unit/` and `tests/aoc_framework/cache/public_api/unit/`.

## Changed for every function, method, error class and data class

```python
# Before (feature 001 to 005)          After (feature 006)
def get_user(*, name: str) -> AocUser   def get_user(name: str) -> AocUser
@dataclass(frozen=True, kw_only=True)   @dataclass(frozen=True)
class CacheLayout: root; account_id     class CacheLayout: root; account_id   # CacheLayout(root, account_id)
class DataFolderRejectedError:          class DataFolderRejectedError:
    def __init__(self, *, source,           def __init__(self, source, folder, reason)
                 folder, reason)
```

- Keyword calls keep working unchanged; positional calls now work in signature order.
- No parameter is renamed, removed or reordered; where a signature had a parameter with a default before one without (possible only when keyword-only), the sweep stops and the order is fixed by hand and listed in the commit.
- Overridden aocd methods of `CachedPuzzle` keep aocd's own signatures.
- `aoc_framework.users`, `.cache`, `.site` keep their `__all__` apart from the additions below.

## Added

```python
aoc_framework.site.repair_settings(dry_run: bool = False) -> RepairReport
aoc_framework.site.RepairReport    # dataclass(dry_run: bool, actions: tuple[RepairAction, ...]); property changed -> bool
aoc_framework.site.RepairAction    # dataclass(kind: Literal["created","added","replaced","backed_up"], subject: str)
```

All three are exported lazily (the table in `site/__init__.py`), are public, and follow the parameter-order rule. Behaviour: [repair-settings.md](repair-settings.md).

## Changed signatures with new parameters

```python
aoc_framework.users.NotInteractiveError(operation: str)       # was NotInteractiveError()
aoc_framework.users.NoDisplayError(operation: str)            # was NoDisplayError()
aoc_framework.users.acquire.require_terminal(operation: str) -> None      # internal
aoc_framework.users.acquire._require_display(operation: str) -> None      # private
aoc_framework.users.acquire._preconditions(operation: str) -> None        # private; collect_session does not change
aoc_framework.users.errors.UserError.details -> dict[str, object]         # new read-only property (a copy)
aoc_framework.users.paths: folder resolution gains `repairing: bool = False`   # skips only the "config.json is a JSON object" check; used by repair_settings only
aoc_framework.private_files.private_path(path: Path) -> PrivatePath       # new keyword factory; PrivatePath derives from Path and cannot take keywords
```

`sign_in`, `enter_token` and `refresh_token` keep their public signatures; each passes its own name (`sign_in` and `refresh_token` through `_preconditions`, `enter_token` through `require_terminal`). Wording: [errors.md](errors.md).

## Annotations

Every public function, method and class of `aoc_framework.users`, `.cache` and `.site` supports `inspect.signature` and `typing.get_type_hints` without error. Names needed by public annotations are imported at run time (a plain or a `lazy from` import with a one-line justified `# noqa: TC00x`); names used only by private code may stay under `TYPE_CHECKING`.

## Removed

Nothing is removed.

## Project-side rule (not framework interface)

Inside this repository every call to a framework function, constructor or method names every argument (guard rules C1 to C3, [call-site-guard.md](call-site-guard.md)). Outside callers may pass positionally.

## Supersession of earlier contracts

The contracts of features 001 to 005 that say "keyword-only" are kept as history and carry a one-line note "superseded for the framework's own signatures by feature 006" at the top.
