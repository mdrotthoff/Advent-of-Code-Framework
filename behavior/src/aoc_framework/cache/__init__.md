# `src/aoc_framework/cache/__init__.py`

## `module level`

The package re-exports the cache errors, the layout classes and the cached puzzle.

Source: `src/aoc_framework/cache/__init__.py:1-31`. The re-exported names are documented in `behavior/src/aoc_framework/cache/errors.md`, `behavior/src/aoc_framework/cache/layout.md` and `behavior/src/aoc_framework/cache/puzzle.md`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| exports | the package is imported | `__all__` holds exactly the nine names `CacheDirectoryError`, `CacheError`, `CacheLayout`, `CachedPuzzle`, `InitialPageUnavailableError`, `InvalidAccountIdError`, `InvalidPuzzleDateError`, `PageNotRecognisedError`, `PuzzlePaths`, and each can be imported from the package | none | test_the_package_exports_exactly_the_documented_names, test_every_exported_name_exists_in_the_package | boundary |
| signatures | the exported callables | their parameters are pinned in order, none is keyword-only, the annotations resolve and each docstring lists the parameters in signature order | none | test_every_public_callable_has_its_parameters_pinned, test_no_public_callable_has_a_keyword_only_parameter, test_every_public_annotation_resolves, test_the_docstring_lists_the_parameters_in_signature_order | boundary |
| positional_calls | each exported callable that takes arguments | a call by position gives the same result as a call by keyword | the call may write to a temporary data folder | test_every_cache_callable_gives_the_same_result_by_position | edge |
