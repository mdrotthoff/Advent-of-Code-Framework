# Errors and validation

## Principles

1. **Fail fast**: validate before expensive work.
2. **Meaningful exceptions**: say what failed, with which value, and how to fix it.
3. **Preserve context**: chain with `raise ... from err`; never swallow.
4. **Handle partial failure**: one bad item does not have to abort a batch.

## Validate early

```python
def create_order(quantity: int, sku: str) -> Order:
    if quantity <= 0:
        raise ValueError(f"quantity must be positive, got {quantity}")
    if not sku:
        raise ValueError("sku must not be empty")
    ...
```

Convert to domain types at the boundary and pass the typed value inward:

```python
class Status(Enum):
    ACTIVE = "active"
    CLOSED = "closed"

def parse_status(raw: str) -> Status:
    try:
        return Status(raw.lower())
    except ValueError as err:
        valid = ", ".join(s.value for s in Status)
        raise ValueError(f"unknown status {raw!r}; expected one of: {valid}") from err
```

For structured, many-field input, use a validation model (see `pydantic.md`).

## Choosing exceptions

- Use the standard ones for what they mean: `ValueError` (right type, wrong
  value), `TypeError`, `KeyError`/`LookupError`, `FileNotFoundError`,
  `PermissionError`, `TimeoutError`, `NotImplementedError`.
- Define a small project hierarchy for conditions callers act on:

```python
class AppError(Exception):
    """Base class for this application's errors."""

class NotFoundError(AppError):
    def __init__(self, kind: str, key: str) -> None:
        super().__init__(f"{kind} {key!r} not found")
        self.kind, self.key = kind, key
```

- Name classes `...Error`; one base so callers can catch the family.
- Map third-party errors at the edge (`except httpx.HTTPError as err: raise
  UpstreamError(...) from err`) so internals do not leak library types.
- Document what a function raises in its docstring (`Raises:`).

## Handling

```python
# GOOD: specific, narrow try body, context kept
try:
    data = json.loads(text)
except json.JSONDecodeError as err:
    raise ConfigError(f"invalid JSON in {path}") from err

# BAD
try:
    do_everything()
except Exception:
    pass
```

- Catch the narrowest type around the smallest body.
- `except Exception` only at a process or request boundary that logs and reports.
- Never use `assert` for runtime validation (stripped with `-O`).
- Use `try/finally` or a context manager for cleanup; `else` for code that must
  run only on success.
- `contextlib.suppress(X)` only where ignoring `X` is the intent, stated in a comment.
- Prefer EAFP (try, then handle) to racy look-before-you-leap checks.
- `ExceptionGroup` and `except*` (3.11+) for concurrent failures.
- Add notes with `err.add_note("...")` (3.11+) instead of rewrapping.

## Partial failures

```python
@dataclass
class BatchResult[T]:
    succeeded: list[T]
    failed: list[tuple[int, Exception]]

def process_all(items: list[Item]) -> BatchResult[Output]:
    result = BatchResult([], [])
    for index, item in enumerate(items):
        try:
            result.succeeded.append(process(item))
        except ProcessingError as err:
            logger.warning("item %d failed: %s", index, err)
            result.failed.append((index, err))
    return result
```

Decide explicitly whether the caller sees partial success, and make the result
type say so. Fail the whole batch only when items depend on each other.

## Error messages

Include the offending value (never a secret), the expectation, and the next
step. Keep messages stable when callers or tests match on them.

## Test the error paths

Each documented exception has a test that asserts its type, message and
attributes, and that the cause is chained.
