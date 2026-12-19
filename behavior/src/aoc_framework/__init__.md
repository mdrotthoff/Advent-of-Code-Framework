# `src/aoc_framework/__init__.py`

## `module level`

The package exposes its version, taken from the identity module, and adds a `NullHandler` to its own logger so that a library prints nothing unless the application configures logging.

Source: `src/aoc_framework/__init__.py:1-16`. The identity itself is documented in `behavior/src/aoc_framework/_about.md`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| version | the package is imported | `__version__` equals `_about.VERSION` | none | test_the_package_exposes_the_version | happy |
| exports | the package is imported | `__all__` is exactly `["__version__"]` | none | test_the_package_exposes_the_version | boundary |
| silent_library | the package is imported and nothing configures logging | the `aoc_framework` logger holds exactly one handler, a `NullHandler`; a warning or error record of a child logger prints nothing on either stream | adds that one handler to the `aoc_framework` logger; no other handler, no level, no `basicConfig` | test_a_fresh_interpreter_logs_nothing_and_the_package_has_a_null_handler | happy |
