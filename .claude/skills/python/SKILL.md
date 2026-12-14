---
name: python
description: >
  Python engineering guidance for any project. Use whenever Python code is
  written, edited, reviewed, refactored, structured, typed, packaged or
  configured: style and naming, docstrings, type hints and type checkers (ty,
  Pyrefly, mypy, pyright), error handling and validation, Pydantic models and
  settings, logging and observability, design and module structure, context
  managers and resource cleanup, retries and timeouts, configuration and
  secrets, uv and pyproject.toml packaging, concurrency, performance, and
  anti-pattern review. Test-writing detail belongs to the pytest skill.
---

# Python

Use this skill whenever Python code is written or reviewed, without being asked.

## Override rule

Values here are defaults. A project's own documents (for example its
contributor guide, coding standard, or lint and type-checker configuration)
override any rule in this skill. When they disagree, follow the project's, and
never "fix" project code toward these defaults. If the project has no written
choice yet, use `references/overrides-template.md` to record one.

## Rules most often broken

1. Annotate every public signature; write `X | None`, not `Optional[X]`.
2. Catch specific exceptions; never a bare `except:`; chain with `raise ... from err`.
3. Validate input at the boundary and convert to domain types early; fail fast.
4. No mutable default arguments; no `== None` (use `is None`); no `import *`.
5. Use `with` for every resource that needs cleanup; clean up unconditionally.
6. Never log or print secrets; log with context, lazily (`logger.info("x %s", v)`).
7. A library creates `logging.getLogger(__name__)` and adds only a `NullHandler`;
   an application configures handlers and levels.
8. Put configuration in typed settings read once at startup, not `os.getenv` everywhere.
9. Give every network call a timeout; retry only transient errors, with backoff, jitter and a cap.
10. Keep I/O apart from business logic; prefer composition to inheritance; wait for
    the third repetition before abstracting.
11. Profile before optimizing; clarity first.
12. Use the tools, not opinions: one formatter-linter (ruff), one type checker, one
    environment tool (uv); commit the lock file.

## Where to look

| Need | Read |
|---|---|
| Naming, imports, docstrings, annotations, narrowing, generics, Protocol, type checkers | `references/style-and-types.md` |
| Exceptions, validation, partial failures | `references/errors-and-validation.md` |
| Pydantic models, validators, settings | `references/pydantic.md` |
| Logging, structured logs, metrics, tracing | `references/logging-and-observability.md` |
| Responsibilities, composition, layers, module and package layout | `references/design-and-structure.md` |
| Context managers, cleanup, retries, timeouts, backoff | `references/resources-and-resilience.md` |
| Environment variables, typed settings, secrets | `references/configuration.md` |
| uv, pyproject.toml, dependency groups, build, publish, scripts | `references/tooling-and-packaging.md` |
| Threads, processes, async, decorators, profiling | `references/concurrency-and-performance.md` |
| Code review checklist | `references/anti-patterns.md` |
| Recording a project's own choices | `references/overrides-template.md` |

Read only the reference that matches the task.

## Working method

- Read the project's own documents and tool configuration first; they win.
- Prefer the simplest design that works; delete dead code before adding patterns.
- Make the change small, run the linter, formatter, type checker and tests, and
  report what you ran and its result.
- When reviewing, use `references/anti-patterns.md` as the checklist and
  explain each finding with the consequence, not only the rule.
