# `src/aoc_framework/users/browser.py`

## `SNAP_ROOT` `(constant)`

The folder below which a snap package's programs live.

Source: `src/aoc_framework/users/browser.py:21`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `Path("/snap")` | test_the_snap_defaults_are_used_when_no_folders_are_given | boundary |

## `SNAPD` `(constant)`

The snap launcher that `/snap/bin/<program>` links resolve to.

Source: `src/aoc_framework/users/browser.py:22`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `Path("/usr/lib/snapd/snapd")` | test_the_snap_defaults_are_used_when_no_folders_are_given | boundary |

## `SNAP_FIREFOX_BINARY` `(constant)`

The binary of the snap-packaged Firefox, used to tell that a launcher script starts it.

Source: `src/aoc_framework/users/browser.py:23`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `Path("/snap/firefox/current/usr/lib/firefox/firefox")` | test_a_launcher_script_on_the_path_puts_the_profile_in_the_snap_folder | boundary |

## `LAUNCHER_HEADER` `(constant)`

The first bytes of a launcher (shell) script.

Source: `src/aoc_framework/users/browser.py:24`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `b"#!"` | test_a_shell_script_is_a_launcher_script | boundary |

## `START_FAILURE_LIMIT` `(constant)`

The default longest summary of a start failure.

Source: `src/aoc_framework/users/browser.py:25`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `200` characters | test_the_summary_is_always_one_short_line | boundary |

## `BrowserGoneError.__init__(message)`

The error a driver session raises when its browser window is gone.

Source: docstring of `BrowserGoneError`, `src/aoc_framework/users/browser.py:30-40`.

| case | message | expected | tests | note |
| ---- | ------- | -------- | ----- | ---- |
| keeps_the_message | `"window closed"` | the exception's text is the message; the parameter is named `message` | test_the_gone_error_keeps_its_message | happy |

## `is_launcher_script(path)`

Says whether the file starts with `#!` (a script) rather than being a program.

Source: docstring of `is_launcher_script`, `src/aoc_framework/users/browser.py:43-57`.

| case | path | expected | tests | note |
| ---- | ---- | -------- | ----- | ---- |
| shell_script | a file whose first bytes are `#!` | `True` | test_a_shell_script_is_a_launcher_script | happy |
| program | a binary file | `False` | test_a_program_is_not_a_launcher_script | happy |
| missing_file | a path that does not exist | `False` (the `OSError` is swallowed) | test_a_missing_file_is_not_a_launcher_script | error |
| unreadable_file | a file that exists but cannot be read | `False` (the `OSError` is swallowed) | test_a_file_that_cannot_be_read_is_not_a_launcher_script | error |
| shorter_than_header | a file with fewer than two bytes | `False` | test_a_file_shorter_than_the_header_is_not_a_launcher_script | boundary |

## `is_snap_executable(path, snap_root, snapd)`

Says whether the resolved path belongs to a snap package: either the snap launcher itself or anything below the snap folder.

Source: docstring of `is_snap_executable`, `src/aoc_framework/users/browser.py:60-79`.

| case | path | snap_root | snapd | expected | tests | note |
| ---- | ---- | --------- | ----- | -------- | ----- | ---- |
| link_into_snap_folder | a link resolving below `snap_root` | a folder | any other path | `True` | test_a_link_into_the_snap_folder_is_a_snap_executable | happy |
| link_to_launcher | a link resolving to `snapd` | any other folder | the launcher | `True` | test_a_link_to_the_snap_launcher_is_a_snap_executable | happy |
| ordinary_program | a program outside both | a folder | another path | `False` | test_an_ordinary_program_is_not_a_snap_executable | happy |
| defaults | any path | `None` | `None` | compared with `/snap` and `/usr/lib/snapd/snapd` | test_the_snap_defaults_are_used_when_no_folders_are_given | boundary |

## `summarize_start_failure(text, limit)`

Reduces the text of a browser start failure to one short line (issue #3): the words joined with single spaces, cut with `...` when longer than `limit`.

Source: docstring of `summarize_start_failure`, `src/aoc_framework/users/browser.py:82-103`.

| case | text | limit | expected | tests | note |
| ---- | ---- | ----- | -------- | ----- | ---- |
| one_line | `"Cannot open the profile folder"` | 200 | the same text | test_the_text_becomes_one_line_of_single_spaced_words | happy |
| spaces_collapse | `"\n\n  spaced    out  \n  second"` | 200 | `"spaced out second"` | test_the_text_becomes_one_line_of_single_spaced_words | edge |
| tabs_and_returns | `"tab\tseparated\r\nlines"` | 200 | `"tab separated lines"` | test_the_text_becomes_one_line_of_single_spaced_words | edge |
| empty | empty | 200 | `"unknown error"` | test_the_text_becomes_one_line_of_single_spaced_words | boundary |
| only_whitespace | whitespace and newlines | 200 | `"unknown error"` | test_the_text_becomes_one_line_of_single_spaced_words | boundary |
| very_long | 500 times `x` | 200 | 200 characters ending in `...` | test_a_very_long_line_is_truncated_with_an_ellipsis | boundary |
| limit_chosen_cut | `"abcdefghij"` | 8 | `"abcde..."` | test_the_limit_can_be_chosen | boundary |
| limit_chosen_exact | `"abcdefgh"` | 8 | `"abcdefgh"` | test_the_limit_can_be_chosen | boundary |
| always_one_short_line | any text | 200 | not empty, no newline, at most 200 characters | test_the_summary_is_always_one_short_line | edge |
