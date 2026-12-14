# Style and types

## Tooling

Let tools settle formatting debates. Use one tool for lint and format
(ruff) and one type checker, both in CI and before each commit.

```toml
[tool.ruff]
line-length = 88            # 100 or 120 are common; follow the project
target-version = "py312"    # the project's minimum supported version

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "C4", "UP", "SIM"]   # or ["ALL"] plus justified ignores
```

```bash
ruff check --fix .
ruff format .
```

## Naming

- Modules and packages: short `snake_case` nouns (`order_processing.py`), no abbreviations.
- Classes: `PascalCase`; acronyms stay uppercase (`HTTPClient`).
- Functions, methods, variables: `snake_case`; booleans read as questions (`is_ready`).
- Constants: `SCREAMING_SNAKE_CASE`. Private names start with one underscore.
- Prefer clarity over brevity; a longer name beats a comment.

## Imports

Three groups separated by a blank line: standard library, third party, local.
Use absolute imports. No wildcard imports. Import modules or names, not both from
one module in two styles. Put imports used only for annotations under
`if TYPE_CHECKING:` when that avoids a cycle or startup cost.

## Docstrings

Every public module, class, function and method has one. Pick one style per
project (Google or NumPy) and keep it.

```python
def process_batch(items: list[Item], max_workers: int = 4) -> BatchResult:
    """Process items concurrently.

    Args:
        items: The items to process. Must not be empty.
        max_workers: Maximum concurrent workers.

    Returns:
        The succeeded items and the failures with their exceptions.

    Raises:
        ValueError: If items is empty.
    """
```

Class docstrings describe purpose and public attributes. Comments explain why,
not what. Keep a README (install, quick start, configuration, development) and a
CHANGELOG (Keep a Changelog sections: Added, Changed, Fixed).

## Annotations

- Annotate all parameters and returns of public functions; annotate attributes and
  module constants where inference is unclear.
- Use built-in generics (`list[int]`, `dict[str, int]`) and `X | None`.
- Use `collections.abc` for parameters (`Sequence`, `Mapping`, `Iterable`), concrete
  types for returns.
- Give complex types a name: `type UserMap = dict[str, list[User]]` (3.12+) or
  `UserMap: TypeAlias = ...`.
- Minimize `Any`; use it for truly dynamic data or untyped third-party code, and
  narrow it at the boundary.
- Justify every `# type: ignore[code]` with a reason and a specific code.

## Narrowing

Make the checker see what you know.

```python
user = find_user(user_id)
if user is None:
    raise UserNotFoundError(user_id)
user.name            # User here, not User | None

valid = [i for i in items if i is not None]   # list[Item]
```

Use `isinstance`, `is None`, `match`, `Literal`, and `TypeGuard` / `TypeIs` for
custom checks. Use `assert_never` in exhaustive `match` or `if` chains.

## Generics and protocols

```python
class Repository[T]:                      # 3.12+; older: class Repository(Generic[T])
    def get(self, key: str) -> T | None: ...

class Closeable(Protocol):                # structural interface, no inheritance
    def close(self) -> None: ...
```

- Bound type variables when the body needs a capability: `T: Comparable`.
- Prefer `Protocol` for what a function needs over a base class.
- `@override` documents intent and lets the checker catch renames.
- `Final` for constants, `ClassVar` for class attributes, `Self` for fluent returns.
- Prefer frozen dataclasses (`@dataclass(frozen=True, slots=True)`) or
  `NamedTuple` for value objects.

## Type checkers

Run exactly one in CI; add another only for a reason. Configure strictness
incrementally with per-module overrides for legacy code.

```toml
[tool.ty.environment]
python-version = "3.12"
[tool.ty.rules]
possibly-unresolved-reference = "error"

[tool.pyrefly]
python-version = "3.12"
project-includes = ["src", "tests"]

[tool.mypy]
python_version = "3.12"
strict = true
warn_unused_ignores = true

[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "strict"
```

ty and Pyrefly are fast Rust checkers; mypy and pyright are the established ones.
Behaviour differs at the edges (inference, overloads, plugins), so do not mix
checkers' ignore comments: use the one the project runs.
