# Anti-patterns checklist

Use when reviewing code or before finalizing a change. Each item: the smell,
the consequence, the fix.

## Infrastructure

- **Scattered timeout/retry logic**: the same try/sleep loop copied around. Fix: one decorator or helper.
- **Double retry**: retries at several layers multiply load and delay. Fix: retry at one layer.
- **Hard-coded configuration**: URLs, keys, flags in code. Fix: typed settings from the environment; secrets never committed.

## Architecture

- **Exposed internal types**: ORM rows or HTTP responses leak through the API. Fix: return domain objects or schemas.
- **Mixed I/O and business logic**: SQL or HTTP inside decision code, untestable without a database. Fix: pass data in, return data out; inject collaborators.
- **God module / `utils` dump**: unrelated helpers together. Fix: split by concept.
- **Import-time side effects**: network or file work at import. Fix: do it in functions called from the entry point.
- **Inheritance for reuse**: deep hierarchies. Fix: composition.

## Error handling

- **Bare or blanket except**: `except:` / `except Exception: pass` hides bugs. Fix: catch specific types; log or re-raise.
- **Lost cause**: raising a new exception without `from err`. Fix: chain.
- **Ignored partial failures**: first error aborts a batch silently or all errors vanish. Fix: collect and report per item.
- **Missing input validation**: bad data reaches deep code. Fix: validate at the boundary.
- **`assert` for validation**: removed with `-O`. Fix: raise explicit exceptions.
- **Error as return value**: `None` or `-1` for failure. Fix: raise, or return a typed result.

## Resources

- **Unclosed resources**: `open()` without `with`. Fix: context managers.
- **Blocking in async**: `time.sleep`, `requests`, heavy CPU in a coroutine. Fix: async APIs or `asyncio.to_thread`.
- **Unbounded concurrency or cache**: memory and connection growth. Fix: pools, semaphores, `maxsize`.
- **No timeout**: a hung call hangs the program. Fix: explicit timeouts everywhere.

## Types

- **Missing type hints** on public APIs. Fix: annotate.
- **Untyped collections** (`list`, `dict`). Fix: `list[Item]`, `dict[str, int]`.
- **`Any` creep and blanket `# type: ignore`**. Fix: narrow, or ignore one specific code with a reason.
- **`Optional` handled by hope**: using a value that may be `None`. Fix: narrow first.

## Language traps

- Mutable default arguments (`def f(x=[])`). Fix: `None` and create inside.
- `== None`, `type(x) == T`, `from m import *`. Fix: `is None`, `isinstance`, explicit imports.
- Modifying a list while iterating it. Fix: build a new one.
- Late-binding closures in loops. Fix: default argument or `functools.partial`.
- String building with `+=` in loops. Fix: `"".join`.
- Catching `BaseException` or `KeyboardInterrupt` unintentionally.
- Comparing floats with `==`. Fix: `math.isclose`.
- Naive `datetime`. Fix: timezone-aware, UTC internally.
- Shadowing built-ins (`id`, `list`, `type`). Fix: other names.
- Global mutable state. Fix: pass state explicitly.

## Logging and secrets

- `print` for diagnostics; f-string log messages; logging secrets or whole request objects; ERROR for expected conditions; a library adding handlers or calling `basicConfig`.

## Testing

- **Only happy paths**: no tests for errors and boundaries. Fix: one test per documented failure and edge.
- **Over-mocking**: mocks mirror the implementation, tests pass while behaviour is broken. Fix: mock only boundaries (network, clock, filesystem); prefer fakes.
- **Several behaviours per test**, order-dependent tests, shared mutable fixtures, sleeping for timing. Fix: one behaviour, isolated, injected clock.
- **Coverage as the goal**: executing lines without asserting. Fix: assert outcomes.

## Quick review checklist

- [ ] Public signatures annotated; checker clean
- [ ] Specific exceptions, chained, documented
- [ ] Input validated at the boundary
- [ ] Resources in `with`; timeouts set
- [ ] No secrets in code, logs or messages
- [ ] Retries only for transient errors, at one layer
- [ ] I/O separated from logic; dependencies injected
- [ ] No mutable defaults, no import-time side effects
- [ ] Errors and edges tested; linter and formatter clean
