# `src/aoc_framework/site/identity.py`

The identification sent with every request: `<package name>/<package version> (<contact>)`, or just `<name>/<version>` when the contact is empty. Name and version come from `aoc_framework._about`; no file is read.

## `DEFAULT_CONTACT_EMAIL`, `SAFE_TOKEN`, `CONTACT_PATTERN` `(constant)`

Source: `src/aoc_framework/site/identity.py:23-26`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| DEFAULT_CONTACT_EMAIL | the owner's default contact, itself a valid address | test_the_default_contact_is_itself_valid_and_the_owners | boundary |
| SAFE_TOKEN | letters, digits and `. _ + -` only | test_an_unsafe_name_or_version_raises_a_clear_error | boundary |
| CONTACT_PATTERN | `local@domain` with at least one dot in the domain | test_acceptable_contacts, test_unacceptable_contacts | boundary |

## `is_valid_contact(address)`

True for an empty text or a simple `local@domain` address with no space, parenthesis, quote, comma or control character.

Source: docstring of `is_valid_contact`, `src/aoc_framework/site/identity.py:29-40`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| acceptable | acceptable addresses | `True` | test_acceptable_contacts | happy |
| empty | an empty text | `True` | test_acceptable_contacts | boundary |
| unacceptable | unacceptable addresses | `False` | test_unacceptable_contacts | error |
| generated | generated addresses of the allowed form | `True` | test_generated_addresses_of_the_allowed_form_are_valid | edge |
| forbidden_character | a forbidden character inserted | `False` | test_inserting_a_forbidden_character_makes_an_address_invalid | edge |

## `project_identity()`

Returns the package's name and version, read at call time (nothing cached) and checked for header-safe characters.

Source: docstring of `project_identity`, `src/aoc_framework/site/identity.py:43-65`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| from_package | the package | name and version come from the package | test_name_and_version_come_from_the_package | happy |
| changed_value | a patched value | takes effect at once | test_a_changed_value_takes_effect_at_once | edge |
| no_file_read | any | no project file is read | test_the_identity_reads_no_project_file | boundary |
| unsafe | an empty or unsafe name or version | `ProjectIdentityError` | test_an_unsafe_name_or_version_raises_a_clear_error | error |
| real_package | the real package | the distribution name and version | test_the_real_identification_is_the_distribution_name_and_version | happy |
| same_as_project_file | the project file | holds the same name and version | test_the_project_file_holds_the_same_name_and_version | boundary |
| non_string | a value that is not text | `ProjectIdentityError` | test_an_unsafe_name_or_version_raises_a_clear_error | error |

## `user_agent(contact_email)`

Builds the identification: `<name>/<version> (<contact_email>)`, without the parentheses for an empty contact.

Source: docstring of `user_agent`, `src/aoc_framework/site/identity.py:68-82`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| with_contact | a valid contact | name, version and contact | test_the_identification_has_name_version_and_contact | happy |
| empty_contact | an empty contact | name and version only | test_an_empty_contact_leaves_name_and_version_only | boundary |
| nothing_private | any | no URL, user name or token | test_the_identification_has_no_url_user_name_or_token | boundary |
| invalid_contact | an invalid contact | `InvalidSettingError` before it can reach a header | test_an_invalid_contact_is_refused_before_it_can_reach_a_header | error |
| unsafe_version | an unsafe version | stops the identification before any request | test_an_unsafe_version_stops_the_identification_before_any_request | error |
| real_client | the real client | the same text reaches a request | test_the_same_text_reaches_a_request_through_the_real_client | happy |
| real_documented | the real package | the documented identification | test_the_real_package_gives_the_documented_identification | happy |
