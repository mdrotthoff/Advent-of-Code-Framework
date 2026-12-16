# `src/aoc_framework/_about.py`

## `NAME`, `VERSION` `(constant)`

The package carries its own identity, so it is the same in a checkout, in a source copy and when installed.

Source: `src/aoc_framework/_about.py:10-11`. A guard test compares `VERSION` with `pyproject.toml` and the lock file.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| NAME | `advent-of-code-framework` | test_the_package_carries_the_distribution_name | boundary |
| VERSION_form | three numeric parts separated by dots (`MAJOR.MINOR.PATCH`) | test_the_version_has_the_strict_three_part_form | boundary |
| fresh_process | a fresh interpreter with no project file and no package metadata reports the same name and version | test_a_fresh_interpreter_reports_the_version_and_the_name | edge |
