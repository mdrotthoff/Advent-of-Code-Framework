# `src/aoc_framework/site/__init__.py`

The package exports its public names lazily (PEP 562): each is imported from its module on first access, so `import aoc_framework.site` loads neither aocd nor any module that needs the aocd gateway.

## module level

Source: `src/aoc_framework/site/__init__.py:1-133`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| lazy_import | `import aoc_framework.site` | no aocd is loaded; names are exported lazily | none | test_importing_the_package_loads_no_aocd_and_exports_lazily | happy |
| name_is_module_object | an exported name | it is the object of its module and is then kept in the module | name cached | test_an_exported_name_is_the_object_of_its_module_and_is_then_kept | happy |
| settings_names | a settings name | it is the object of the settings module | none | test_the_settings_names_are_the_objects_of_the_settings_module | happy |
| repair_names | a repair name | it is the object of the repair module | none | test_the_repair_names_are_the_objects_of_the_repair_module | happy |
| unlock_names | an unlock name | it is the object of the unlock module | none | test_the_unlock_names_are_the_objects_of_the_unlock_module | happy |
| submission_names | a submission name | it is the object of the submission module | none | test_the_submission_names_are_the_objects_of_the_submission_module | happy |
| error_names | an error name | it resolves to a `SiteError` class | none | test_every_error_name_resolves_to_a_site_error_class | happy |
| all_and_dir | `__all__` and `dir()` | `__all__` matches the export table and `dir()` lists it | none | test_all_matches_the_export_table_and_dir_lists_it | edge |
| unknown_name | an unknown attribute | `AttributeError` | none | test_an_unknown_name_raises_attribute_error | error |
| any_first_import | any module of the package | it can be the first import without a cycle | none | test_each_module_can_be_the_first_import_without_a_cycle | edge |
| gate_annotations | the gate's annotations | they resolve without loading aocd | none | test_the_gate_annotations_resolve_without_loading_aocd | edge |
| signatures_pinned | every public callable | its parameters are pinned, none is keyword-only, the docstring lists them in order | none | test_every_public_callable_has_its_parameters_pinned | boundary |
| annotations_resolve | every public annotation | it resolves | none | test_every_public_annotation_resolves | boundary |
| positional_calls | every site callable | called by position it gives the same result as by keyword | none | test_every_site_callable_gives_the_same_result_by_position | boundary |
