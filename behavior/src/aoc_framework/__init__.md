# `src/aoc_framework/__init__.py`

## `module level`

The package exposes its version, taken from the identity module.

Source: `src/aoc_framework/__init__.py:1-13`. The identity itself is documented in `behavior/src/aoc_framework/_about.md`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| version | the package is imported | `__version__` equals `_about.VERSION` | none | test_the_package_exposes_the_version | happy |
| exports | the package is imported | `__all__` is exactly `["__version__"]` | none | test_the_package_exposes_the_version | boundary |
