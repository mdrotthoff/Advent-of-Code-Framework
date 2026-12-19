# `src/aoc_framework/users/__init__.py`

## `module level`

Re-exports the public API of the users package: every function takes the user's name explicitly, there is no default or ambient user, and tokens are never shown. The module has no behavior of its own beyond the names it exports; each name is documented once, in the module that defines it.

Source: module docstring; `src/aoc_framework/users/__init__.py:1-100`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| names_resolve | the package is imported | every name in `__all__` is an attribute; `AocUser`, `AccountDetails`, `UserSummary` and every public function are exported | test_all_names_resolve_and_the_expected_types_are_exported | happy |
| errors_exported | the errors module | every `UserError` subclass is exported and is the same object as in `errors` | test_every_user_error_is_exported | happy |
| no_default_user | every public function | `name` and `user` parameters have no default | test_no_public_function_has_an_implicit_default_user | boundary |
| import_configures_aocd | a fresh interpreter | importing the package configures aocd to the project data folder and creates nothing | test_importing_the_package_configures_aocd | edge |
