# `src/aoc_framework/site/__init__.py`

The package exports its public names lazily (PEP 562): each is imported from its module on first access, so `import aoc_framework.site` loads neither aocd nor any module that needs the aocd gateway.
## module level

Source: `src/aoc_framework/site/__init__.py:1-11`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| lazy_import | `import aoc_framework.site` | no aocd is loaded; names are exported lazily | none | test_importing_the_package_loads_no_aocd_and_exports_lazily | happy |

## `__all__` and `_EXPORTS` `(module level)`

Source: `src/aoc_framework/site/__init__.py:56-114`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| all_matches_exports | `__all__` and the export table | they hold the same names | test_all_matches_the_export_table_and_dir_lists_it | boundary |

## `__getattr__(name)`

Imports an exported name from its module the first time it is used and keeps it in the module.

Source: docstring of `__getattr__`, `src/aoc_framework/site/__init__.py:117-135`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| name_is_module_object | an exported name | it is the object of its module and is then kept in the module | name cached | test_an_exported_name_is_the_object_of_its_module_and_is_then_kept | happy |
| kept_after_first_use | an exported name after its first access | it is found in the module without another lookup | name cached | test_an_exported_name_is_the_object_of_its_module_and_is_then_kept | edge |
| settings_names | a settings name | it is the object of the settings module | none | test_the_settings_names_are_the_objects_of_the_settings_module | happy |
| repair_names | a repair name | it is the object of the repair module | none | test_the_repair_names_are_the_objects_of_the_repair_module | happy |
| unlock_names | an unlock name | it is the object of the unlock module | none | test_the_unlock_names_are_the_objects_of_the_unlock_module | happy |
| submission_names | a submission name | it is the object of the submission module | none | test_the_submission_names_are_the_objects_of_the_submission_module | happy |
| error_names | an error name | it resolves to a `SiteError` class | none | test_every_error_name_resolves_to_a_site_error_class | happy |
| unknown_name | an unknown attribute | raises `AttributeError` with the text `module 'aoc_framework.site' has no attribute '<name>'` | none | test_an_unknown_name_raises_attribute_error | error |

## `__dir__()`

Lists the exported names together with the module's own attributes.

Source: docstring of `__dir__`, `src/aoc_framework/site/__init__.py:138-140`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| lists_exports | `dir(site)` | every exported name is listed | test_all_matches_the_export_table_and_dir_lists_it | happy |
| lists_own_attributes | `dir(site)` | the module's own attributes are listed too | test_all_matches_the_export_table_and_dir_lists_it | edge |
| sorted_once | `dir(site)` | the names are sorted and none is repeated | test_all_matches_the_export_table_and_dir_lists_it | boundary |
