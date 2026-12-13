# `src/aoc_framework/users/_aocd.py`

## `module level`

Importing the gateway configures aocd before aocd is first imported, then exports the few aocd names the package needs.

Source: module docstring (research R-02, FR-002, FR-018), `src/aoc_framework/users/_aocd.py:15-38`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| configured_before_import | a fresh interpreter, a data folder chosen | aocd's data and config folders are the chosen folder and the log filter is attached | no folder is created that did not exist | test_a_fresh_interpreter_gets_aocd_configured_before_it_is_imported | happy |
| policy_installed | the gateway is imported | the request policy is installed on aocd's `http` client | the client's headers identify the project and a limiter is set; nothing is created in the working folder | test_importing_the_gateway_installs_the_request_policy_and_creates_nothing, test_the_gateway_installs_the_request_policy_on_aocds_client | happy |
| exports | the gateway is imported | `__all__` holds exactly the 14 documented names and each is an attribute | `default_user` is not exported | test_the_gateway_exports_exactly_the_documented_names_and_no_default_user | boundary |
| aocd_objects | the gateway is imported | `http`, `AOC_TZ`, `coerce`, `NON_ANSWER` and `get_soup` are aocd's own objects | none | test_the_gateway_exports_aocds_own_objects_under_these_names | happy |
| parser_loader | `load_example_parser(name="reference")` | returns the reference parser function | none | test_the_gateway_loads_the_reference_example_parser | happy |
| single_importer | the whole package source | only `users/_aocd.py` imports aocd | none | test_only_the_gateway_module_imports_aocd | boundary |
