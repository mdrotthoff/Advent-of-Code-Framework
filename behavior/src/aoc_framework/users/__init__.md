# `src/aoc_framework/users/__init__.py`

## `module level`

Re-exports the public API of the users package: every function takes the user's name explicitly, there is no default or ambient user, and tokens are never shown. The module has no behavior of its own beyond the names it exports; each name is documented once, in the module that defines it.

Source: module docstring; `src/aoc_framework/users/__init__.py:1-100`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| names_resolve | the package is imported | every name in `__all__` is an attribute; `AocUser`, `AccountDetails`, `UserSummary` and every public function are exported | test_all_names_resolve_and_the_expected_types_are_exported | happy |
| errors_exported | the errors module | every `UserError` subclass is exported and is the same object as in `errors` | test_every_user_error_is_exported | happy |
| unverified_creators_hidden | `add_user`, `replace_token` | not attributes of the package and not in `__all__`; they stay internal functions of the registry (their docstring says internal) | test_the_functions_that_create_unverified_entries_are_not_public, test_they_stay_internal_functions_of_the_registry | boundary |
| no_default_user | every public function | `name` and `user` parameters have no default | test_no_public_function_has_an_implicit_default_user | boundary |
| parameters_pinned | every public callable | its parameters equal the pinned table; a changed table is reported naming the key; every public function is in the table | test_every_public_callable_has_its_parameters_pinned, test_a_changed_table_is_reported_naming_the_key, test_every_public_function_is_covered_by_the_parameter_table | boundary |
| not_keyword_only | every public callable | no parameter is keyword-only | test_no_public_callable_has_a_keyword_only_parameter | boundary |
| position_equals_keyword | every public callable | calling by position gives the same result as by keyword | test_every_users_callable_gives_the_same_result_by_position | edge |
| docstring_order | every public callable | its docstring lists the parameters in signature order | test_the_docstring_lists_the_parameters_in_signature_order | boundary |
| annotations_resolve | every public annotation | resolves at run time | test_every_public_annotation_resolves | boundary |
| import_configures_aocd | a fresh interpreter | importing the package configures aocd to the project data folder and creates nothing | test_importing_the_package_configures_aocd | edge |
| no_browser_library | the package source and the dependencies | no source file mentions selenium; selenium is not a declared dependency | test_no_source_file_of_the_users_package_mentions_selenium, test_selenium_is_not_a_declared_dependency | boundary |
