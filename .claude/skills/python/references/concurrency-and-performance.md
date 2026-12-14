# Concurrency and performance

## Choosing a model

| Work | Use | Why |
|---|---|---|
| Many waiting I/O calls, async libraries available | `asyncio` | one thread, cheap tasks |
| I/O with blocking libraries | `ThreadPoolExecutor` | the GIL is released while waiting |
| CPU-bound pure Python | `ProcessPoolExecutor` / `multiprocessing` | separate interpreters |
| CPU-bound numeric | NumPy or native extensions | vectorized, releases the GIL |
| Free-threaded builds (3.13+) | threads for CPU work, after measuring | check dependency support |

Measure before choosing; concurrency adds failure modes.

## Threads and processes

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor(max_workers=8) as pool:
    futures = {pool.submit(fetch, url): url for url in urls}
    for future in as_completed(futures):
        url = futures[future]
        try:
            handle(url, future.result())
        except FetchError as err:
            logger.warning("%s failed: %s", url, err)
```

- Bound the pool; one failure must not hide the others.
- Share as little mutable state as possible; guard it with `threading.Lock`, or use `queue.Queue`.
- Processes need picklable arguments and results; keep payloads small.

## asyncio

```python
async def fetch_all(urls: list[str]) -> list[bytes]:
    async with httpx.AsyncClient(timeout=10) as client:
        async with asyncio.TaskGroup() as group:      # 3.11+; cancels siblings on failure
            tasks = [group.create_task(client.get(u)) for u in urls]
    return [t.result().content for t in tasks]
```

- Never block the event loop (`time.sleep`, blocking I/O, heavy CPU); use
  `await asyncio.sleep`, async clients, or `await asyncio.to_thread(func, ...)`.
- Bound concurrency with `asyncio.Semaphore`; use `asyncio.timeout()`.
- Handle `CancelledError` by cleaning up and re-raising.
- Keep tasks referenced (a bare `create_task` result can be garbage collected).
- One `asyncio.run()` at the entry point; do not nest loops.
- Use `async with` / `async for` for resources and streams.

## Decorators

```python
import functools, time
from collections.abc import Callable

def timed[**P, R](func: Callable[P, R]) -> Callable[P, R]:      # 3.12+ syntax
    @functools.wraps(func)                                       # keep name and docstring
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.debug("%s took %.3fs", func.__name__, time.perf_counter() - start)
    return wrapper
```

Always use `functools.wraps`; type with `ParamSpec` so the checker keeps the
signature. A decorator with arguments is a factory returning the decorator. Use
decorators for cross-cutting concerns (timing, retry, caching), not business logic.

## Performance

1. **Profile first**: `cProfile` (`python -m cProfile -o out.prof script.py`,
   view with `pstats` or snakeviz), `py-spy` for running processes, `tracemalloc`
   or `memray` for memory, `timeit` for micro-benchmarks.
2. Fix the algorithm and data structure before micro-optimizing: `dict`/`set` for
   lookups, `collections.deque` for queues, `bisect` for sorted data, `heapq` for top-k.
3. Use built-ins and the standard library (implemented in C): `sum`, `sorted`,
   `itertools`, `str.join`, `collections.Counter`.
4. Generators and iterators for large data; avoid materializing lists you only loop over.
5. Cache pure, expensive calls: `functools.cache` / `lru_cache(maxsize=...)`
   (arguments must be hashable; mind memory growth).
6. Hoist invariant work out of loops; avoid repeated attribute lookups in hot loops only after profiling.
7. `__slots__` or `@dataclass(slots=True)` for many small objects.
8. Batch I/O (bulk queries, buffered writes); avoid N+1 calls.
9. Consider NumPy/pandas/Polars for numeric tables, Cython/Rust for proven hot spots.
10. Keep benchmarks reproducible and compare before and after; record the result.

Common pitfalls: optimizing without measuring, string concatenation in loops
(O(n^2)), repeated `list.index`/`in list` on large lists, premature caching with
stale data, shared mutable defaults, and unbounded caches.
