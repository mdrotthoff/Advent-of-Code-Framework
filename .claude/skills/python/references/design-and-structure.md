# Design and structure

## Principles

1. **KISS**: the simplest solution that works. Delete dead code before adding patterns.
2. **Single responsibility**: one reason to change per function, class and module.
3. **Composition over inheritance**: combine small objects; inherit only for true "is-a" with a stable base.
4. **Rule of three**: tolerate duplication twice; abstract on the third use.
5. **Explicit over clever**; readable beats elegant.
6. **Small functions**: about 20 to 50 lines, one purpose, few parameters (group related ones in a dataclass).

```python
# Simple beats clever
def get_user(user_id: str) -> User:
    return db.query(User).get(user_id)

# Instead of a factory and registry for two cases:
def make_exporter(kind: str) -> Exporter:
    return {"csv": CsvExporter, "json": JsonExporter}[kind]()
```

## Separate concerns and inject dependencies

Keep I/O (HTTP, database, files, clock) at the edges; keep decisions in pure
functions that take data and return data.

```python
class OrderService:
    def __init__(self, repo: OrderRepository, clock: Callable[[], datetime]) -> None:
        self._repo = repo
        self._clock = clock

    def close_overdue(self) -> list[Order]:
        now = self._clock()
        return [self._repo.close(o) for o in self._repo.open() if o.due < now]
```

Constructor injection makes the class testable with a fake and shows its
dependencies. Define the dependency as a `Protocol` the service needs, not as a
concrete class.

## Layers (when the project is big enough)

```text
api / cli      parse input, call services, format output
services       business rules; no framework or SQL
repositories   persistence; return domain objects, not ORM rows
models         dataclasses / entities / value objects
```

Dependencies point inward (api -> services -> repositories -> models). Do not
return ORM models or HTTP response objects from services. Add layers only when
the code needs them; a script does not.

Domain-driven grouping (by feature rather than layer) suits larger systems:
`orders/{models,service,repository}.py`, `billing/...`.

## Modules and packages

- One concept per file; consider splitting at 300 to 500 lines.
- Prefer flat hierarchies; add depth only for a real sub-domain.
- `src/` layout for distributable packages (`src/pkg/...`), so tests run against
  the installed package, not the working directory.
- Define the public API explicitly with `__all__` and re-export from the package
  `__init__`; everything else is private by omission or leading underscore.
- Avoid circular imports by moving shared types down a layer or importing inside
  `TYPE_CHECKING`.
- Absolute imports; relative imports only inside a tightly coupled subpackage.
- Keep `__init__.py` light: re-exports and the version, no work at import time.
- Do not run code on import (no network, no file creation, no global mutable
  state initialization with side effects).

```python
# pkg/__init__.py
from pkg.client import Client
from pkg.errors import PkgError

__all__ = ["Client", "PkgError"]
```

## Data and value objects

- `@dataclass(frozen=True, slots=True)` for immutable records; `NamedTuple` for
  small tuples; `TypedDict` for dict-shaped data you do not own; `Enum` for closed sets.
- Do not inherit from `dict` or `list` to add behaviour; wrap.
- Avoid boolean flags that switch behaviour; use two functions or an enum.
- Return early to flatten nesting; avoid more than three levels of indentation.

## Documentation of structure

Keep a README that explains the layout and how to run, test and release. Name
modules after their content (`user_repository.py`, not `utils2.py`); a `utils`
module is a smell once it holds unrelated things.

## Troubleshooting design

- Class explosion: replace with functions and data.
- Mocking everything to test: the class does too much or hides its dependencies.
- Changes ripple everywhere: responsibilities are mixed; split by reason to change.
