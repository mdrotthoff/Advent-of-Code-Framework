# `tools/registry_check.py`

Checks the project's package registry before a version is published. It is run by the manual `publish` job (and `registry_probe`) of the pipeline, never on its own. It fails closed: any answer that cannot be trusted refuses the upload. It writes no file and uses the standard library only. No credential, header or repository address (which carries a token in CI) is ever printed; an error is reported by its status code or class name only. Exit status: 0 allowed, 1 refused or not checkable (one line names the reason), 2 a bad argument.

## `TIMEOUT` `(constant)`

Source: `tools/registry_check.py:46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a request or git call is given up after 20 seconds | test_a_server_that_never_answers_is_given_up_on, test_a_hung_git_is_stopped_by_the_timeout | boundary |

## `MAX_PAGES` `(constant)`

Source: `tools/registry_check.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | at most 20 pages are followed | test_too_many_pages_cannot_be_checked | boundary |

## `PER_PAGE` `(constant)`

Source: `tools/registry_check.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | 100 entries are asked for per page | test_the_next_page_is_followed_with_100_per_page | boundary |

## `ALTERNATIVE_TOKEN` `(constant)`

Source: `tools/registry_check.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the variable `REGISTRY_CHECK_TOKEN` names an alternative credential | test_the_alternative_token_wins_and_is_sent_as_private_token | boundary |

## `CheckError`

The registry cannot be checked; its text is the reason and never a secret.

Source: `tools/registry_check.py:52-53`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| reason_only | any cause | the text names the reason only | test_the_repository_url_is_never_printed_even_if_git_prints_it | boundary |

## `Settings`

Where to ask, with which credential, and what the tip check compares: `api_url`, `project_id`, `header`, `token`, and optional `repository_url`, `commit`, `branch`. A frozen value.

Source: docstring of `Settings`, `tools/registry_check.py:56-66`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | no tip fields | the tip fields are empty | test_the_job_token_is_sent_as_job_token_by_default | happy |

## `normalise(name)`

Returns a package name in its PEP 503 normalised form (runs of `-`, `_` and `.` become one `-`, lower case).

Source: `tools/registry_check.py:69-71`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| pep_503 | names with mixed case and separators | the normalised form | test_names_are_normalised_as_in_pep_503 | happy |

## `read_package(pyproject)`

Returns the name and version of the package in the project file.

Source: docstring of `read_package`, `tools/registry_check.py:74-89`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| valid | a project file | its name and version | test_the_package_is_read_from_the_project_file | happy |
| unreadable | a file that cannot be read | `CheckError` | test_an_unreadable_project_file_cannot_be_checked | error |
| incomplete | no name or no version | `CheckError` | test_a_project_file_without_name_or_version_cannot_be_checked | error |
| not_text | a name or version that is not text | `CheckError` | test_a_name_or_version_that_is_not_text_cannot_be_checked | error |

## `is_listed(entries, name, version)`

True when an entry has this package's normalised name and exact version; every entry is compared because the API filter may match loosely; the entry's status is not looked at.

Source: docstring of `is_listed`, `tools/registry_check.py:92-113`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| same_name_and_version | an entry with the same name and exact version | `True`, whatever its status | test_a_package_is_listed_only_for_the_same_name_and_exact_version, test_a_listed_version_stops_the_job_whatever_its_status | happy |
| other_version_or_package | another version or another package | `False` | test_another_version_or_another_package_does_not_block | edge |
| bad_entry | an entry without a string name or version | `CheckError` | test_an_entry_without_a_name_or_version_cannot_be_checked | error |

## `required(environment, name)`

Returns the value of a required variable, or raises `CheckError` naming only the variable.

Source: `tools/registry_check.py:116-127`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| present | the variable is set | its value | test_the_job_token_is_sent_as_job_token_by_default | happy |
| missing | unset or empty | `CheckError` "missing NAME" | test_a_missing_setting_cannot_be_checked_and_names_the_variable | error |

## `build_settings(arguments, environment)`

Combines the options and the environment into the settings of one run: an option overrides its variable (`CI_API_V4_URL`, `CI_PROJECT_ID`); a set `REGISTRY_CHECK_TOKEN` wins and is sent as `PRIVATE-TOKEN`, otherwise the variable named by `--token-env` (default `CI_JOB_TOKEN`) is sent as `JOB-TOKEN`; with `--require-tip` the repository address, commit and default branch variables are required too. A trailing `/` of the API address is dropped.

Source: docstring of `build_settings`, `tools/registry_check.py:130-165`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| job_token | only the job token | header `JOB-TOKEN` | test_the_job_token_is_sent_as_job_token_by_default | happy |
| alternative_token | the alternative token set | header `PRIVATE-TOKEN`, it wins | test_the_alternative_token_wins_and_is_sent_as_private_token | edge |
| alternative_only | the alternative token set | it is the only credential sent | test_the_alternative_token_is_the_only_credential_sent | edge |
| options_override | options given | they override the variables and name the token variable | test_the_options_override_the_environment_and_name_the_token_variable | edge |
| missing_setting | a needed variable absent | `CheckError` naming the variable | test_a_missing_setting_cannot_be_checked_and_names_the_variable | error |
| missing_tip_setting | `--require-tip` and a tip variable absent | `CheckError` | test_a_missing_tip_setting_cannot_be_checked | error |

## `open_page(settings, query)` and `fetch_packages(settings, filters)`

`open_page` makes one GET of the package list and returns the response (a 2xx answer only); redirects are never followed, so the credential is never sent to another address. `fetch_packages` returns every listed entry, following the next-page header up to `MAX_PAGES`; any status but 200 (`HTTP <code>`), a network error (the class name), a body that is not a JSON list, or too many pages raises `CheckError`.

Source: docstrings of both functions, `tools/registry_check.py:168-225`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| paged | a next-page header | the next page is followed with 100 per page | test_the_next_page_is_followed_with_100_per_page | happy |
| too_many_pages | more than 20 pages | `CheckError` | test_too_many_pages_cannot_be_checked | error |
| other_status | any status but 200 | `CheckError` "HTTP code" | test_any_other_status_cannot_be_checked | error |
| bad_body | a body that is not a JSON list | `CheckError` | test_an_unusable_body_cannot_be_checked | error |
| redirect | a redirect | not followed, the token goes nowhere else | test_a_redirect_is_not_followed_and_the_token_goes_nowhere_else | edge |
| refused_connection | a refused connection | reported by class name only | test_a_refused_connection_is_reported_by_class_name_only | error |
| no_answer | a server that never answers | given up on after the timeout | test_a_server_that_never_answers_is_given_up_on | error |

## `is_tip(settings)`

True when the commit is the tip of the default branch of the remote. The remote address is passed to git only; git's standard error is discarded; empty or failed output counts as unreadable.

Source: docstring of `is_tip`, `tools/registry_check.py:228-253`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| tip | a local remote whose branch is at the commit | `True` | test_the_tip_of_a_local_remote_is_read_and_compared | happy |
| unreadable | a remote that cannot be read | `False` | test_an_unreadable_remote_is_not_the_tip | error |
| empty_output | git prints nothing | `False` | test_empty_output_from_git_is_not_the_tip | edge |
| prefix_only | a commit that only starts like the tip | `False` | test_a_commit_that_only_starts_like_the_tip_is_not_the_tip | edge |
| failing_git | git fails though it printed the commit | `False` | test_a_failing_git_is_not_the_tip_even_if_it_printed_the_commit | error |
| hung_git | git hangs | stopped by the timeout, `False` | test_a_hung_git_is_stopped_by_the_timeout | error |
| address_not_printed | git prints the address | it is never printed | test_the_repository_url_is_never_printed_even_if_git_prints_it | boundary |

## `parse_arguments(argv)`

Options: `--probe`, `--require-tip`, `--api-url`, `--project-id`, `--token-env` (default `CI_JOB_TOKEN`), `--pyproject` (default `pyproject.toml`). A bad argument exits with status 2.

Source: `tools/registry_check.py:256-274`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| bad_argument | an unknown option | exit status 2 | test_a_bad_argument_gives_exit_status_two | error |
| options | the documented options | parsed into the namespace | test_the_options_override_the_environment_and_name_the_token_variable | happy |

## `probe(settings)`, `verify(settings, pyproject)`, `run(arguments, environment)`

`probe` lists the registry only and reports how many packages it could list (status 0), or why the list is not usable (status 1). `verify` refuses (status 1) a version the registry already lists and allows (status 0) any other. `run` first checks the tip when `--require-tip` is set (status 1 and no registry request when the commit is not the tip), then probes or verifies.

Source: docstrings of the three functions, `tools/registry_check.py:277-319`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| not_listed | a version that is not listed | status 0, "is not in the registry" | test_a_version_that_is_not_listed_may_be_published | happy |
| listed | a version that is listed | status 1, nothing uploaded | test_a_listed_version_stops_the_job_whatever_its_status | error |
| probe_counts | `--probe` | reports how many packages it could list | test_the_probe_reports_how_many_packages_it_could_list | happy |
| probe_refused | `--probe` and an unusable list | names why, status 1 | test_the_probe_names_why_the_list_is_not_usable | error |
| tip_first | `--require-tip` and not the tip | status 1 before the registry is asked | test_the_tip_is_checked_before_the_registry_is_asked | edge |

## `main(argv=None, environment=None)`

Runs the check and returns the exit status (0, 1 or 2): a bad argument gives its status, a `CheckError` gives one line "cannot check the registry (reason); nothing was uploaded" and status 1. The environment defaults to the process environment. Run as a script it exits with that status.

Source: docstring of `main`, `tools/registry_check.py:322-342`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| cannot_check | a failure to check | one line naming the reason, status 1 | test_any_other_status_cannot_be_checked | error |
| as_script | run as a script | exits with the status | test_the_module_can_run_as_a_script | happy |
| bad_argument | a bad argument | status 2 | test_a_bad_argument_gives_exit_status_two | error |
