# `src/aoc_framework/cache/__init__.py`

## `module level`

The package re-exports the cache errors, the layout classes and the cached puzzle.

Source: `src/aoc_framework/cache/__init__.py:1-31`. The re-exported names are documented in `behavior/src/aoc_framework/cache/errors.md`, `behavior/src/aoc_framework/cache/layout.md` and `behavior/src/aoc_framework/cache/puzzle.md`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| exports | the package is imported | `__all__` holds exactly the nine names `CacheDirectoryError`, `CacheError`, `CacheLayout`, `CachedPuzzle`, `InitialPageUnavailableError`, `InvalidAccountIdError`, `InvalidPuzzleDateError`, `PageNotRecognisedError`, `PuzzlePaths`, and each can be imported from the package | none | test_the_package_exports_exactly_the_documented_names, test_every_exported_name_exists_in_the_package | boundary |
