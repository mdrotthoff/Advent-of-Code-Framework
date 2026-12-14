# Logging and observability

## Library versus application

| | Library | Application |
|---|---|---|
| Logger | `logger = logging.getLogger(__name__)` | same |
| Handlers | only `logging.getLogger("pkg").addHandler(logging.NullHandler())` in the package `__init__` | configures handlers, level and format once at startup |
| Level / `basicConfig` / disabling | never | owns them |
| Output | records only | decides where they go |

A library that adds real handlers or sets levels takes the choice away from
every program that imports it. Name loggers after the module so the application
can tune any subtree (`logging.getLogger("pkg.http").setLevel(...)`).

## Calls

```python
logger.info("fetched %d rows from %s", count, table)    # lazy %-style arguments
logger.exception("sync failed for %s", account_id)       # inside except; adds the traceback
```

- Never `print` for diagnostics in library or service code.
- Do not build the message with f-strings in the call (formatting happens even when the level is off); linters flag it (`G004`).
- Log an exception once, where it is handled. If you re-raise, do not also log.
- Never log secrets, tokens, passwords, or full personal data; mask (`***1234`) or omit. Check exception messages and `repr()` of objects that hold them.

## Levels

| Level | Use |
|---|---|
| DEBUG | internal detail useful when diagnosing; off by default |
| INFO | normal, significant events (started, finished, counts) |
| WARNING | unexpected but handled; the operator may want to know |
| ERROR | an operation failed and needs investigation |
| CRITICAL | the process cannot continue |

Do not cry wolf: an expected condition (a cache miss, a retry that succeeds) is
not ERROR. A library should log sparingly at INFO.

## Application setup

```python
import logging, sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
```

Use `logging.config.dictConfig` for several handlers; read the level from
configuration. Use `QueueHandler`/`QueueListener` to keep slow handlers off hot
paths. Use `warnings.warn(msg, DeprecationWarning, stacklevel=2)` for things
the caller must change, not logging.

## Structured logging (applications)

Log events with fields so they can be searched.

```python
import structlog

structlog.configure(processors=[
    structlog.contextvars.merge_contextvars,
    structlog.processors.add_log_level,
    structlog.processors.TimeStamper(fmt="iso"),
    structlog.processors.JSONRenderer(),
])
log = structlog.get_logger()
log.info("order_created", order_id=order.id, total=order.total)
```

Use consistent field names (`request_id`, `user_id`, `operation`, `duration_ms`).
Standard-library alternative: a `logging.Filter` that adds fields from a
`contextvars.ContextVar`, and a JSON formatter.

## Correlation IDs

Create an ID at the edge of a request or job, store it in a `ContextVar`
(`structlog.contextvars.bind_contextvars(request_id=...)`), include it in every
record, and pass it to downstream calls (a header such as `X-Request-ID`). It
works across `async` tasks; for threads copy the context (`contextvars.copy_context().run`).

## Metrics and tracing

- The four golden signals: latency, traffic, errors, saturation.
- Counters for events, histograms for durations, gauges for current values.
- Bound label cardinality: never use user IDs, URLs with IDs, or free text as labels.
- Instrument at boundaries with a decorator or context manager so business code stays clean.
- Tracing (OpenTelemetry): one span per unit of work, attributes for IDs, propagate context across calls.
- Add alerts; metrics nobody watches do nothing.

## Testing logs

Assert on records with the test framework's log capture (pytest `caplog`):
level, logger name and message, and that secrets are absent. Reset any logging
configuration a test changes.
