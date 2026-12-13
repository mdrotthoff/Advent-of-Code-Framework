# `src/aoc_framework/site/policy.py`

The request policy: every request is identified and spaced. `install` puts it on aocd's one process-wide HTTP client. aocd builds a request's headers before it calls its limiter, so the client's header mapping is replaced by one that refreshes the `User-Agent` whenever the headers are merged for a request, and the limiter refreshes it as well. The refresh reads the current settings, so a changed contact or a reload shows on the next request.

## `USER_AGENT` `(constant)`

Source: `src/aoc_framework/site/policy.py:36`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| USER_AGENT | `"User-Agent"`, the header the policy keeps current | test_the_limiter_sets_the_identification_and_waits_on_the_gate | boundary |

## `IdentifiedHeaders(entries, refresh)`

A header dictionary that keeps the `User-Agent` equal to the identification. Merging with `|` first calls `refresh` on itself, then returns a plain merged dictionary.

Source: docstring of `IdentifiedHeaders`, `src/aoc_framework/site/policy.py:58-71`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| merge_refreshes | a merge for one request | the identification is made current first | test_merging_the_headers_for_a_request_refreshes_the_identification_first | happy |
| keeps_entries | existing entries | they are kept | test_the_headers_keep_the_entries_they_already_had | edge |

## `install(client, gate=None, settings_source=None)`

Puts the policy on a client and returns the gate. Installing again with neither argument keeps the installation and its gate; a new `gate` or `settings_source` replaces it. Without a `gate`, one is built that reads its gap from the settings; without a `settings_source`, the settings files of the data folder are used.

Source: docstring of `install`, `src/aoc_framework/site/policy.py:74-113`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| returns_gate | a client | none | returns the gate and changes nothing a request has not asked for | headers and limiter replaced | test_install_returns_the_gate_and_changes_nothing_a_request_has_not_asked_for | happy |
| limiter | a request | none | the limiter sets the identification and waits on the gate | sleeps | test_the_limiter_sets_the_identification_and_waits_on_the_gate | happy |
| contact_change | a changed or empty contact | none | applies on the next request | none | test_a_contact_change_or_an_empty_contact_applies_on_the_next_request | edge |
| install_again | a second install, no arguments | none | the gate and the header mapping are kept | none | test_installing_again_without_arguments_keeps_the_gate_and_the_header_mapping | edge |
| replace | a new gate or source | gate or source | the installation is replaced | none | test_installing_with_a_new_gate_or_source_replaces_the_installation | edge |
| bad_contact | an unusable contact | none | the request stops before the gate | none | test_an_unusable_contact_stops_the_request_before_the_gate | error |
| bad_project | an unreadable project identity | none | the request stops | none | test_an_unreadable_project_file_stops_the_request | error |
| default_source | no source | none | the settings files decide the gap | none | test_the_default_source_is_the_settings_files_and_the_gap_comes_from_them | happy |
| follows_setters | no source, a setter used | none | the next request follows the setter | none | test_the_default_source_follows_the_setters_on_the_next_request | edge |
| every_request | every kind of request, two accounts | none | the same identification | none | test_every_kind_of_request_for_two_accounts_carries_the_same_identification | happy |
| first_not_delayed | the first request | none | not delayed | none | test_the_first_request_is_not_delayed | happy |
| alternating_burst | an alternating burst | none | spaced by at least the gap at the server | none | test_an_alternating_burst_is_spaced_by_at_least_the_gap_at_the_server | edge |
| concurrent | concurrent requests | none | slots spaced by at least the gap | none | test_concurrent_requests_get_slots_spaced_by_at_least_the_gap | edge |
| changed_gap_or_contact | a changed gap or contact | none | affects the next request | none | test_a_changed_gap_or_contact_affects_the_next_request | edge |
| settings_file_header | a header in the settings file | none | used from the very first request | none | test_the_header_in_the_settings_file_is_used_from_the_very_first_request | edge |

## aocd compatibility (module level)

The policy relies on the shape of aocd's client; a guard fails when the installed aocd differs.

Source: `src/aoc_framework/site/policy.py:1-24`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| verified_version | the installed aocd | it is the version the design was verified against | none | test_the_installed_aocd_is_the_version_the_design_was_verified_against | boundary |
| client_parts | aocd's client | it has the parts the policy replaces | none | test_the_client_has_the_parts_the_policy_replaces | boundary |
| one_client | every module | uses the same client object | none | test_every_module_uses_the_same_client_object | boundary |
| merge_then_limiter | a request | merges its headers and then calls the limiter | none | test_a_request_merges_its_headers_and_then_calls_the_limiter | boundary |
| no_token_headers | a request without a token | uses the headers object itself | none | test_a_request_without_a_token_uses_the_headers_object_itself | boundary |
| submission_names | the names the submission flow relies on | still have their shape | none | test_the_aocd_names_the_submission_flow_relies_on_still_have_their_shape | boundary |
