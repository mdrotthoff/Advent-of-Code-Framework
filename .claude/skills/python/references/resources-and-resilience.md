# Resources and resilience

## Context managers

Every resource that needs cleanup (files, sockets, locks, connections,
temporary state) is acquired with `with`. Cleanup runs even on exceptions.

```python
class Connection:
    def __enter__(self) -> "Connection":
        self._conn = open_connection()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self._conn.close()          # unconditional
        return False                # never suppress unless that is the documented intent
```

Prefer the decorator for simple cases:

```python
from contextlib import contextmanager

@contextmanager
def transaction(conn):
    conn.begin()
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
```

- Async: `async with`, `__aenter__`/`__aexit__`, `@asynccontextmanager`.
- Several or a dynamic number of resources: `contextlib.ExitStack` / `AsyncExitStack`.
- `contextlib.closing(obj)` for objects with `.close()` but no `with` support;
  `suppress(X)` only when ignoring `X` is intended; `nullcontext()` as an optional no-op.
- Support both `with` and explicit `close()` when callers may need either.
- Document whether `__exit__` suppresses exceptions (almost always: it does not).
- Do not return from a generator-based manager before `yield`; always `yield` once.

## Streaming and accumulation

Process large inputs lazily with generators and iterators; accumulate text with
`"".join(parts)` or `io.StringIO`, not repeated `+=`. Close streams on early exit
(use `with` around the generator or `try/finally`).

## Timeouts

Every network or subprocess call has a timeout; defaults are often "forever".

```python
response = httpx.get(url, timeout=httpx.Timeout(5.0, connect=2.0))
subprocess.run(cmd, check=True, timeout=30)
asyncio.timeout(10)          # 3.11+ context manager
```

## Retries

Retry only **transient** failures (timeouts, connection resets, 429, 502/503/504).
Never retry bugs, validation errors, or authentication failures. Make the
operation idempotent (or use an idempotency key) before retrying writes.

```python
from tenacity import (retry, retry_if_exception_type, stop_after_attempt,
                      stop_after_delay, wait_exponential_jitter, before_sleep_log)

@retry(
    retry=retry_if_exception_type((ConnectionError, TimeoutError)),
    stop=stop_after_attempt(5) | stop_after_delay(60),     # cap attempts and total time
    wait=wait_exponential_jitter(initial=0.5, max=20),     # exponential backoff + jitter
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def fetch(url: str) -> bytes: ...
```

- **Backoff** gives a struggling service time to recover; **jitter** keeps many
  clients from retrying together.
- Honor `Retry-After` when the server sends it.
- Retry at one layer only; retries at every layer multiply (3 x 3 x 3 attempts).
- Log every retry; high retry rates mean a real problem.
- Without a library: a small loop with `time.sleep(min(cap, base * 2**n) * random.uniform(0.5, 1))`.
- For HTTP, retry on status codes with a predicate (`retry_if_result`) and on
  exceptions together; do not retry non-idempotent requests blindly.

## Fail gracefully

For non-critical paths return a cached or default value and log it; for
critical paths fail clearly. Consider a circuit breaker when a dependency stays
down, a bulkhead (separate pools) to isolate it, and a fallback that is tested.

## Rate limits and caching

Respect rate limits: throttle (a token bucket or a minimum interval), cache
responses that do not change (`functools.lru_cache`, `cache`, or a disk cache
keyed by input), and send a descriptive User-Agent. Make cache keys include
everything that changes the answer.

## Testing

Inject the sleeper/clock and the callable so tests run instantly; test that
retries stop, that non-transient errors do not retry, and that cleanup runs on
the error path.
