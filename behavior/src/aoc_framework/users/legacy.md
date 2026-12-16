# `src/aoc_framework/users/legacy.py`

## `LegacyTokens.__init__(directory, lock)`

Describes the old token file `tokens.json` in the private data folder; nothing is read or written yet.

Source: docstring of `LegacyTokens.__init__`, `src/aoc_framework/users/legacy.py:41-48`.

| case | directory | lock | expected | tests | note |
| ---- | --------- | ---- | -------- | ----- | ---- |
| file_name | any folder | `None` | the reader's `path` is `<directory>/tokens.json` | test_the_token_reader_reads_names_and_tokens | happy |
| default_lock | any folder | `None` | the lock waits five seconds (`LockSettings()` default of `JsonStore`) | test_a_reader_without_lock_settings_waits_five_seconds | boundary |

## `LegacyTokens._validate(raw)`

Private; called by the inherited `JsonStore.read` with the decoded object. Checks that names are valid and tokens are strings, and registers every non-empty token with the log redaction filter.

Source: docstring of `LegacyTokens._validate`; `src/aoc_framework/users/legacy.py:51-60`. The file errors before this point (unreadable, empty, not JSON, not an object) belong to `behavior/src/aoc_framework/users/store_core.md`.

| case | raw | expected | effects | tests | note |
| ---- | --- | -------- | ------- | ----- | ---- |
| names_and_tokens | `{"alex": "made-up", "sam": ""}` | `{"alex": "made-up", "sam": ""}` (an empty token means registered without a token yet) | none | test_the_token_reader_reads_names_and_tokens, test_both_old_files_read_back_and_are_left_untouched | happy |
| bad_name | `{"Bad Name": "x"}` | raises `DamagedTokenFileError` for the file path | none | test_the_token_reader_rejects_what_the_old_store_rejected | error |
| token_not_a_string | `{"alex": 5}` | raises `DamagedTokenFileError` for the file path | none | test_the_token_reader_rejects_what_the_old_store_rejected | error |
| not_an_object | `[]` | raises `DamagedTokenFileError` for the file path (the check is in `JsonStore.read`) | none | test_the_token_reader_rejects_what_the_old_store_rejected | error |
| tokens_are_masked | `{"alex": "made-up"}` | the tokens are returned | `TOKEN_FILTER.register(token="made-up")` is called for each non-empty token; an empty token is not registered | test_reading_tokens_masks_each_non_empty_token | edge |

## `LegacyAccounts.__init__(directory, lock)`

Describes the old account file `users.json` in the private data folder; nothing is read or written yet.

Source: docstring of `LegacyAccounts.__init__`, `src/aoc_framework/users/legacy.py:67-74`.

| case | directory | lock | expected | tests | note |
| ---- | --------- | ---- | -------- | ----- | ---- |
| file_name | any folder | `None` | the reader's `path` is `<directory>/users.json` | test_the_account_reader_reads_records | happy |
| default_lock | any folder | `None` | the lock waits five seconds (default of `JsonStore`) | test_a_reader_without_lock_settings_waits_five_seconds | boundary |

## `LegacyAccounts._validate(raw)`

Private; called by the inherited `JsonStore.read`. Checks that every name is valid and every value is a well-formed account record (`check_record`).

Source: docstring of `LegacyAccounts._validate`; `src/aoc_framework/users/legacy.py:77-85`.

| case | raw | expected | effects | tests | note |
| ---- | --- | -------- | ------- | ----- | ---- |
| records | `{"alex": {"provider": "github", "account_name": "octocat", "account_id": "1001", "wait_limit": 5}}` | the same mapping | none | test_the_account_reader_reads_records, test_both_old_files_read_back_and_are_left_untouched | happy |
| record_incomplete | `{"alex": {"provider": "github"}}` | raises `DamagedTokenFileError` for the file path | none | test_the_account_reader_rejects_what_the_old_store_rejected | error |
| bad_name | `{"Bad Name": <valid record>}` | raises `DamagedTokenFileError` | none | test_the_account_reader_rejects_what_the_old_store_rejected | error |
| unsupported_provider | `{"alex": {..., "provider": "x"}}` | raises `DamagedTokenFileError` (`check_record` returns `None`) | none | test_the_account_reader_rejects_what_the_old_store_rejected | error |
| files_left_untouched | both old files present | both are read | neither file's bytes change | test_both_old_files_read_back_and_are_left_untouched | edge |
