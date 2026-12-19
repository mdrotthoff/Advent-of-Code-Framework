# `tools/history_audit.py`

A read-only audit of the whole git history before anything is published. It is run from the project root by the owner only, never from CI or a background job. It reads every commit that every branch, tag and remote-tracking reference of the clone reaches (and `HEAD`) through two streamed git commands and reports four kinds of finding: token-like text, secret-bearing path, puzzle material and private term. A finding is a commit, a kind and a path, never the text that matched. Findings the owner reviewed are listed, each with a reason and a ceiling, in the data file `tools/history_audit.toml`; every other finding, every accepted entry over its ceiling and every stale entry fails the run. The script never writes to the repository, never fetches, and never reads the working tree except the data file. It uses the standard library and `tools.session_snapshot` only. Exit status: 0 clean, 1 findings or git/repository problems, 2 a bad argument or data file.

## `TOKEN` `(constant)`

Source: `tools/history_audit.py:39`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the kind name `token-like text` | test_findings_are_listed_sorted_with_counts_and_exit_one | boundary |

## `SECRET` `(constant)`

Source: `tools/history_audit.py:40`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the kind name `secret-bearing path` | test_findings_are_listed_sorted_with_counts_and_exit_one | boundary |

## `PUZZLE` `(constant)`

Source: `tools/history_audit.py:41`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the kind name `puzzle material` | test_findings_are_listed_sorted_with_counts_and_exit_one | boundary |

## `PRIVATE` `(constant)`

Source: `tools/history_audit.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the kind name `private term` | test_findings_are_listed_sorted_with_counts_and_exit_one | boundary |

## `KINDS` `(constant)`

Source: `tools/history_audit.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the four kind names in report order: token-like text, secret-bearing path, puzzle material, private term | test_findings_are_listed_sorted_with_counts_and_exit_one | boundary |

## `PATH_KINDS` `(constant)`

Source: `tools/history_audit.py:44`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | secret-bearing path and puzzle material are the kinds of a path alone | test_a_secret_path_and_puzzle_path_are_findings_even_without_added_lines | boundary |

## `DEFAULT_DATA` `(constant)`

Source: `tools/history_audit.py:45`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the default data file is `tools/history_audit.toml` | test_the_data_file_inside_the_repository_may_hold_the_private_terms | boundary |

## `STAGED` `(constant)`

Source: `tools/history_audit.py:46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the staged changes are one more commit named `STAGED` | test_the_staged_mode_audits_the_commit_about_to_be_made | boundary |

## `FRAMEWORK_SOURCE` `(constant)`

Source: `tools/history_audit.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a private term under `src/aoc_framework/` is never accepted | test_a_private_term_under_the_framework_source_is_never_accepted | boundary |

## `SECRET_FOLDERS` `(constant)`

Source: `tools/history_audit.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the data and local folders and the account files are places where a credential is kept | test_a_secret_bearing_path_is_recognised | boundary |

## `SECRET_FILES` `(constant)`

Source: `tools/history_audit.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the data and local folders and the account files are places where a credential is kept | test_a_secret_bearing_path_is_recognised | boundary |

## `PUZZLE_NAMES` `(constant)`

Source: `tools/history_audit.py:50`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | names of puzzle inputs and html files outside `docs`, `tests`, `specs` are puzzle material | test_puzzle_material_is_recognised_by_its_path | boundary |

## `HTML_FREE_FOLDERS` `(constant)`

Source: `tools/history_audit.py:51`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | names of puzzle inputs and html files outside `docs`, `tests`, `specs` are puzzle material | test_puzzle_material_is_recognised_by_its_path | boundary |

## `WILDCARDS` `(constant)`

Source: `tools/history_audit.py:52`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a pattern that matches a probe path would accept every path and is refused | test_path_patterns_follow_full_match_semantics | boundary |

## `PROBE_PATHS` `(constant)`

Source: `tools/history_audit.py:53-65`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a pattern that matches a probe path would accept every path and is refused | test_path_patterns_follow_full_match_semantics | boundary |

## `PINS` `(constant)`

Source: `tools/history_audit.py:68-79`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the host's git configuration cannot change the shape of the diff | test_the_hostile_configuration_is_really_read_by_plain_git, test_the_audit_asks_for_the_isolated_configuration | boundary |

## `DIFF_FLAGS` `(constant)`

Source: `tools/history_audit.py:80-89`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the host's git configuration cannot change the shape of the diff | test_the_hostile_configuration_is_really_read_by_plain_git, test_the_audit_asks_for_the_isolated_configuration | boundary |

## `RECORD_START` `(constant)`

Source: `tools/history_audit.py:90`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the record and reference formats of the streamed commands | test_the_parser_agrees_with_git_on_generated_histories, test_ref_records_are_split_with_multiline_contents | boundary |

## `REF_FORMAT` `(constant)`

Source: `tools/history_audit.py:91`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the record and reference formats of the streamed commands | test_the_parser_agrees_with_git_on_generated_histories, test_ref_records_are_split_with_multiline_contents | boundary |

## `ESCAPES` `(constant)`

Source: `tools/history_audit.py:92`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | how quoted and unprintable path characters are written and read | test_unusual_characters_in_a_path_are_escaped, test_an_octal_escape_in_a_quoted_name_is_decoded | boundary |

## `UNQUOTE` `(constant)`

Source: `tools/history_audit.py:93-101`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | how quoted and unprintable path characters are written and read | test_unusual_characters_in_a_path_are_escaped, test_an_octal_escape_in_a_quoted_name_is_decoded | boundary |

## `AuditError`, `UsageError`, `DataFileError`

`AuditError` stops the audit (exit status 1). `UsageError` is a bad argument (exit status 2). `DataFileError` is a missing or invalid data file (a `UsageError`, exit status 2); the text names the problem and never a term.

Source: `tools/history_audit.py:104-113`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| audit_error | a problem of git or the repository | one line, status 1 | test_a_folder_that_is_not_a_repository_is_refused | error |
| usage_error | a bad argument | status 2 | test_a_missing_message_file_is_a_bad_argument | error |
| data_error | an invalid data file | one line, status 2 | test_an_invalid_or_missing_data_file_gives_exit_two_and_one_line | error |

## `CommitStart`

One event of the history stream: a commit (or the staged changes) begins. Frozen dataclass with `commit` (the id); it has no behavior of its own.

Source: `tools/history_audit.py:119-123`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| commit_start | a log record | the first event holds the commit id | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |

## `Message`

One event of the history stream: the message of the commit that just began. Frozen dataclass with `text`.

Source: `tools/history_audit.py:126-130`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | a log record | the second event holds the message text | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |

## `PathTouched`

One event of the history stream: a file appears in the diff of the current commit. Frozen dataclass with `path`.

Source: `tools/history_audit.py:133-137`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| path_touched | a log record with a diff | one event per file in the diff | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |

## `AddedLine`

One event of the history stream: a line the current commit adds to the current file. Frozen dataclass with `text`.

Source: `tools/history_audit.py:140-144`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| added_line | a log record with a diff | one event per added line | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |

## `Event`

Source: `tools/history_audit.py:147`.

The union of `CommitStart`, `Message`, `PathTouched` and `AddedLine`; a type alias with no behavior of its own.

## `Finding`

One finding: `Finding(commit, kind, path, where)`. Frozen dataclass; it never holds the text that matched.

Source: `tools/history_audit.py:150-157`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| finding_no_text | any finding | holds the commit, kind and path only | test_no_line_holds_a_term_a_token_or_matching_text | boundary |

## `Entry`

One accepted entry of the data file: `Entry(kind, path, reason, max_occurrences)`. Frozen dataclass built by `parse_entry` (see its section for the cases).

Source: `tools/history_audit.py:160-167`.

## `DataFile`

The private terms and the accepted entries: `DataFile(terms, entries)`. Frozen dataclass built by `parse_document`.

Source: `tools/history_audit.py:170-175`.

## `Result`

The outcome of matching the findings against the accepted entries: the lists `unaccepted`, `over`, `stale` and `coverage`. A mutable dataclass (the only one of the group) built by `apply_entries`.

Source: `tools/history_audit.py:178-185`.

## `RefRecord`

One reference: `RefRecord(object_id, object_type, contents)`. Frozen dataclass built by `parse_ref_records`.

Source: `tools/history_audit.py:188-194`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| ref_record | a reference | its id, type and contents | test_ref_records_are_split_with_multiline_contents | happy |

## `is_secret_path(path)`, `is_puzzle_path(path)`

`is_secret_path`: true for a path in or named like a place where a credential is kept (the data and local folders, `.env*` files except `.env.example`, the account files). `is_puzzle_path`: true for a solution file `src/aoc/y*/day_*.py`, a puzzle-input file name, or an html file outside the documentation, test and specification folders.

Source: docstrings of both, `tools/history_audit.py:200-220`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| secret | a secret-bearing path | `True` | test_a_secret_bearing_path_is_recognised | happy |
| looks_secret | a path that only looks secret | `False` | test_a_path_that_only_looks_secret_is_not | edge |
| puzzle | puzzle material by its path | `True` | test_puzzle_material_is_recognised_by_its_path | happy |
| sounds_like_puzzle | a path that only sounds like puzzle material | `False` | test_a_path_that_only_sounds_like_puzzle_material_is_not | edge |

## `has_private_term(text, terms)`, `has_token(text)`, `path_matches(pattern, path)`

`has_private_term` is a case-insensitive substring test of one line. `has_token` uses the shared token patterns of `tools.session_snapshot`; a lock-file hash entry is not a token and a bare hash is. `path_matches` matches a whole path against a pattern (`**` spans folders), case-sensitive.

Source: docstrings of the three functions, `tools/history_audit.py:223-236`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| term | text with a term in other case | `True` | test_a_private_term_is_a_case_insensitive_substring_of_one_line | happy |
| token | a token in an added line | a finding of its path | test_a_token_in_an_added_line_is_a_finding_of_its_path | happy |
| lock_hash | a lock-file entry and a bare hash | the entry is not a token, the bare hash is | test_a_lock_file_entry_is_not_a_token_and_a_bare_hash_is | edge |
| pattern | patterns with wildcards | full-match semantics | test_path_patterns_follow_full_match_semantics | happy |

## `c_unquote`, `take_quoted`, `strip_side`, `read_name`, `split_git_header`, `side_path`, `parse_ref_records`

The pure helpers of the log parser. Quoted names are decoded including octal escapes; a path is read exactly from `diff --git a/P b/P` (split in the middle even if the name holds spaces) and taken from the `+++` (or for a deleted file the `---`) line when the halves differ. `parse_ref_records` splits the output of `for-each-ref` into records.

Source: `tools/history_audit.py:242-310 and 419-434`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| octal | an octal escape in a quoted name | decoded | test_an_octal_escape_in_a_quoted_name_is_decoded | edge |
| ref_records | a reference listing | split with multiline contents | test_ref_records_are_split_with_multiline_contents | happy |
| no_refs | no references | no records | test_no_refs_gives_no_records | boundary |

## `parse_stream(lines)`

A lazy generator over the byte lines of `git log -p`, splitting on newline only. It yields the commit start, the message, each touched path and each added line. Non-UTF-8 content is decoded with replacement.

Source: `tools/history_audit.py:404-416`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| record | a record | a commit, a message and the diff events | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |
| several_records | several records in a row | separated | test_several_records_in_a_row_are_separated | happy |
| newline_only | other line separators | only a newline splits a line | test_only_a_newline_splits_a_line | edge |
| lazy | a stream | the parser is lazy | test_the_parser_is_lazy | boundary |
| staged_shape | the staged diff | has no record header but the same shape | test_the_staged_diff_has_no_record_header_but_the_same_shape | edge |
| agrees_with_git | generated histories | the parser agrees with git | test_the_parser_agrees_with_git_on_generated_histories | happy |

## `Parser`

A line-by-line state machine (`idle`, `message`, `header`, `hunk`) over the byte lines of the log stream. The methods have a section each below.

Source: `tools/history_audit.py:313-401`.

## `Parser.__init__()`

Starts in the `idle` state with an empty message, one prefix column and no pending header; it has no behavior beyond that and is exercised by every parser test.

Source: `tools/history_audit.py:322-328`.

## `Parser.feed(raw)`

Yields the events of one line: a record start flushes the pending header and starts a message; a `diff --git` or `diff --cc` line starts a diff; an `@@` line starts a hunk and counts its prefix columns; other lines go to the hunk or the header.

Source: `tools/history_audit.py:331-349`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| record_start_and_hunk | a record with a diff | a commit, a message, a path and the added lines | test_a_record_gives_a_commit_a_message_and_the_diff_events | happy |
| combined_hunk | a combined hunk | counts only lines added against every parent | test_a_combined_hunk_counts_only_lines_added_against_every_parent | edge |
| octopus | an octopus hunk | three prefix columns | test_an_octopus_hunk_uses_three_prefix_columns | edge |

## `Parser.feed_message(raw)`

Collects a message line; the first NUL byte ends the message and the parser goes idle. Non-UTF-8 text is decoded with replacement.

Source: `tools/history_audit.py:370-379`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| empty_message_merge | an empty message and a clean merge | only the commit and the message | test_an_empty_message_and_a_clean_merge_give_only_the_commit_and_the_message | edge |
| no_trailing_newline | a message without a trailing newline | still ends at the marker | test_a_message_without_a_trailing_newline_still_ends_at_the_marker | edge |

## `Parser.feed_hunk(raw)`

Yields an added line when every prefix column is `+` (several in a merge); a line of any other kind is dropped.

Source: `tools/history_audit.py:364-368`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| plus_plus_content | a content line that begins with `++` | is added text | test_a_content_line_beginning_with_plus_plus_is_added_text | edge |
| not_added | removed, context and marker lines | are not added text | test_removed_context_and_marker_lines_are_not_added_text | edge |
| non_utf8 | non-UTF-8 content | decoded with replacement | test_non_utf8_content_is_decoded_with_replacement | edge |
| long_line | a very long line | one added line | test_a_very_long_line_is_one_added_line | edge |
| marker_in_binary | a record marker inside a binary hunk line | does not start a record | test_a_record_marker_inside_a_binary_hunk_line_does_not_start_a_record | edge |

## `Parser.start_diff(raw)`

Begins the diff of one file: flushes a pending header, enters `header`, and yields the path at once when it is clear (`diff --cc` or an equal-halves `diff --git`); otherwise keeps the raw header as pending.

Source: `tools/history_audit.py:387-401`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| header_path | a diff header | its path is read exactly | test_the_path_of_a_diff_header_is_read_exactly | happy |
| path_only | a deleted file, a mode change, an empty file | only the path | test_a_deleted_file_a_mode_change_and_an_empty_file_give_only_the_path | edge |

## `Parser.feed_header(raw)`

Reads the `---` and `+++` lines of a header with no clear path yet; the `+++` path is chosen, or the `---` path for a deleted file.

Source: `tools/history_audit.py:351-362`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| unequal_halves | a header with unequal halves | the path comes from the `+++` header | test_a_path_with_unequal_halves_is_taken_from_the_plus_header | edge |
| unclear_plus | an unclear header with an index line | still finds the `+` path | test_an_unclear_header_with_an_index_line_still_finds_the_plus_path | edge |
| unclear_deleted | an unclear header for a deleted file | uses the `-` path | test_an_unclear_header_for_a_deleted_file_uses_the_minus_path | edge |
| unclear_none | an unclear header with no path at all | gives no path | test_an_unclear_header_with_no_path_at_all_gives_no_path | edge |

## `Parser.flush()`

Yields the best-effort path of a header whose path never became clear (the raw text, decoded with replacement) and clears it.

Source: `tools/history_audit.py:381-385`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| unclear_raw | an unclear header with no path lines | reported raw at the end | test_an_unclear_header_with_no_path_lines_is_reported_raw_at_the_end | edge |

## `tag_message_findings`, `collect_findings`, `path_findings`, `text_findings`

`collect_findings` yields each distinct finding of an event stream once (commit, kind, path, where). A path alone gives secret-bearing path, puzzle material and (unless exempt) private term findings; an added line gives token-like text and (unless the path is exempt) private term findings; a commit message gives only a token finding, a private term in a message is not a finding; a tag message with a token gives a finding that carries the tag id. The exempt paths (the data file) may hold private terms.

Source: docstrings, `tools/history_audit.py:438-504`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| once | the same finding repeated in a commit | reported once per commit, kind and path | test_a_finding_is_reported_once_per_commit_kind_and_path | edge |
| two_commits | the same secret in two commits | two findings | test_the_same_secret_in_two_commits_is_two_findings | edge |
| path_only | a secret or puzzle path with no added lines | findings | test_a_secret_path_and_puzzle_path_are_findings_even_without_added_lines | happy |
| private_term | a term in an added line and in a path | found | test_a_private_term_is_found_in_an_added_line_and_in_a_path | happy |
| exempt | the data file's own path | exempt for private terms only | test_the_data_files_own_path_is_exempt_for_private_terms_only | edge |
| message_token | a token in a commit message | a path-less finding | test_a_token_in_a_commit_message_is_a_path_less_finding | happy |
| message_term | a private term in a message | not a finding | test_a_private_term_in_a_message_is_not_a_finding | edge |
| tag_message | a tag message with a token | carries the tag id | test_a_tag_message_finding_carries_the_tag_id | happy |

## The data file: `refuse`, `required_text`, `parse_term`, `check_pattern`, `check_ceiling`, `parse_entry`, `parse_document`, `load_data_file`

`load_data_file` reads and validates the data file (private terms and accepted entries). An unreadable file, bad UTF-8, invalid TOML, an unknown key (top level, term or entry), a wrong shape, a term without text, two terms equal ignoring case, two entries of the same kind and path, an unknown kind, a missing path or reason, and a missing or bad ceiling all raise `DataFileError` naming the entry number and the problem, never a term. A ceiling (`max_occurrences`, an integer of at least 1) is required except for a private-term pattern entry. A wildcard path is allowed for the private term kind only; `**` must be a whole path component; and a pattern that matches a probe path (it would accept every path) is refused.

Source: docstrings, `tools/history_audit.py:510-651`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| valid | a valid file | loaded | test_a_valid_file_is_loaded | happy |
| terms_only | a file with only terms | valid | test_a_file_with_only_terms_is_valid | edge |
| refusals | each invalid case | refused naming the problem | test_each_refusal_names_the_problem | error |
| duplicate_entry | two identical entries | refused | test_two_identical_entries_are_refused | error |
| term_text | a term without text | refused | test_a_private_term_must_have_text | error |
| duplicate_term | two terms equal ignoring case | refused | test_two_terms_equal_ignoring_case_are_refused | error |
| invalid_file | invalid TOML, unknown key, bad encoding | refused | test_invalid_toml_an_unknown_key_and_bad_encoding_are_refused | error |
| missing_file | a missing file or a directory | refused | test_a_missing_file_and_a_directory_are_refused | error |
| pattern_rules | path patterns | full-match semantics, restrictions by kind | test_path_patterns_follow_full_match_semantics | edge |
| shapes | unknown keys and wrong shapes | refused | test_unknown_keys_and_wrong_shapes_are_refused | error |
| run_exit | an invalid or missing data file in a run | exit 2 and one line | test_an_invalid_or_missing_data_file_gives_exit_two_and_one_line | error |

## `apply_entries(findings, entries)` and `first_match(finding, entries)`

A finding with a path is covered by the first entry of its kind whose pattern matches; a message finding and a private-term finding under the framework source are never covered. An entry over its ceiling is reported once and its findings are not repeated; an entry that matches nothing is stale.

Source: docstrings of both, `tools/history_audit.py:657-700`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| exact_entry | an exact entry | accepts its path and counts the occurrences | test_an_exact_entry_accepts_its_path_and_counts_the_occurrences | happy |
| term_pattern | a private-term pattern | accepts every path under it | test_a_private_term_pattern_accepts_every_path_under_it | happy |
| kind_must_match | another kind | does not accept | test_a_kind_must_match_to_accept | edge |
| over_ceiling | an entry over its ceiling | over, its findings not repeated | test_an_entry_over_its_ceiling_is_over_and_its_findings_are_not_repeated | error |
| stale | an entry that matches nothing | stale | test_an_entry_that_matches_nothing_is_stale | error |
| message | a message finding | never accepted | test_a_message_finding_is_never_accepted | edge |
| framework_source | a private term under the framework source | never accepted | test_a_private_term_under_the_framework_source_is_never_accepted | edge |

## `escape`, `display_path`, `sort_key`, `finding_line`, `render_report`, `summary`

`render_report` returns the report lines and the exit status: findings sorted by kind, path and commit (a message finding has its own line shape, a tag message too), then the over-ceiling, stale ("stale (allowed)" with `--allow-stale`) and coverage lines, the audited head and the one-line summary with the counts (marked partial when stale entries are allowed). The status is 1 for an unaccepted finding, an entry over its ceiling or a stale entry (unless allowed), else 0. A path that holds a private term or a token is shown as `<redacted path N>` (numbered by first appearance, the same path keeps its number) unless revealed; other paths are escaped (quotes, backslashes, unprintable characters). No line holds a term, a token or matching text, and the report is repeatable.

Source: docstrings, `tools/history_audit.py:703-794`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| clean | a clean result | the summary and exit 0 | test_a_clean_result_gives_the_summary_and_exit_zero | happy |
| sorted | findings | listed sorted with counts, exit 1 | test_findings_are_listed_sorted_with_counts_and_exit_one | happy |
| message_lines | message findings | their own lines, counted | test_message_findings_have_their_own_lines_and_count | edge |
| contract_lines | over, stale and coverage | lines follow the contract | test_over_stale_and_coverage_lines_follow_the_contract | edge |
| allow_stale | `--allow-stale` | reported without failing, summary marked | test_allow_stale_reports_without_failing_and_marks_the_summary | edge |
| redacted | a path with a term or a token | redacted everywhere | test_a_path_with_a_private_term_or_a_token_is_redacted_everywhere | edge |
| redaction_number | the same redacted path | keeps its number | test_the_same_redacted_path_keeps_its_number | edge |
| reveal | `--reveal-paths` | the real path, nothing else changes | test_reveal_shows_the_real_path_and_changes_nothing_else | edge |
| escaped | unusual characters in a path | escaped | test_unusual_characters_in_a_path_are_escaped | edge |
| repeatable | the same result twice | the same report | test_the_report_is_repeatable | boundary |
| no_text | any report | no term, token or matching text | test_no_line_holds_a_term_a_token_or_matching_text | boundary |
| redacted_run | a run with a private-term path | redacted unless revealed | test_a_path_with_a_private_term_is_redacted_unless_revealed | happy |

## The git layer: `git_ok`, `check_repository`, `head_id`, `log_arguments`, `history_events`, `staged_events`, `message_of_tag`, `check_refs`, `not_a_commit`, `walk_tag`, `git_text_of`

`check_repository` refuses a folder that is not a repository, a shallow clone and a partial clone (`AuditError`). `history_events` streams every commit that a branch, tag or remote reference (and `HEAD`) reaches with the pinned, isolated git configuration, including merge resolutions, and works for a detached, unborn or empty repository. `staged_events` presents the staged changes as one more commit named `STAGED`, with the proposed message (NUL bytes replaced, so a token after one is still found). `check_refs` checks that every reference ends at a commit (a reference to a blob, also through a tag chain, is a hard stop that names only the object id) and scans the message of every tag on a chain once.

Source: docstrings, `tools/history_audit.py:800-934`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| every_kind | a history with every kind | each found; a removed secret keeps its adding commit | test_every_kind_is_found_and_a_removed_secret_keeps_its_adding_commit | happy |
| side_branch | a secret only on a side branch | found once | test_a_secret_only_on_a_side_branch_is_found_once | edge |
| merge_resolution | a secret only in a merge resolution | found | test_a_secret_that_exists_only_in_a_merge_resolution_is_found | edge |
| tag_or_remote_only | commits reachable only from a tag or remote | found | test_commits_reachable_only_from_a_tag_or_a_remote_ref_are_found | edge |
| head_states | a detached head, an unborn head, an empty repository | work | test_a_detached_head_and_an_unborn_head_and_an_empty_repository_work | edge |
| head_named_file | a work-tree file named `HEAD` | not ambiguous | test_a_work_tree_file_named_head_is_not_ambiguous | edge |
| commit_count | any run | the summary count equals git's count | test_the_summary_commit_count_equals_the_count_git_reports | boundary |
| message_tokens | tokens in messages | findings that cannot be accepted | test_tokens_in_messages_are_findings_that_cannot_be_accepted | edge |
| inner_tag | an inner tag on a chain | its message is scanned | test_the_message_of_an_inner_tag_on_a_chain_is_scanned | edge |
| shared_inner_tag | tags that share an inner tag | its message is reported once | test_tags_that_share_an_inner_tag_report_its_message_once | edge |
| blob_chain | a reference to a blob through a tag chain | a hard stop | test_a_ref_to_a_blob_even_through_a_tag_chain_is_a_hard_stop | error |
| blob_direct | a reference straight to a blob | a hard stop | test_a_ref_straight_to_a_blob_is_a_hard_stop | error |
| shallow_partial | a shallow or partial clone | refused | test_a_shallow_clone_and_a_partial_clone_are_refused | error |
| not_repository | a folder that is not a repository | refused | test_a_folder_that_is_not_a_repository_is_refused | error |
| awkward_paths | awkward paths | found and shown escaped | test_awkward_paths_are_found_and_shown_escaped | edge |
| special_files | symlinks, mode changes, binary and empty files | do not stop the run | test_symlinks_mode_changes_binary_files_and_empty_files_do_not_stop_the_run | edge |
| spaces_in_repo_path | a repository path with spaces | works | test_a_repo_path_with_spaces_works | edge |
| binary_token | a token in a binary file; a root commit | found; the root is not hidden | test_a_token_in_a_binary_file_is_found_and_a_root_commit_is_not_hidden | edge |
| renamed_secret | a file renamed to a secret path | found | test_a_file_renamed_to_a_secret_path_is_found | edge |
| replacement_ref | a replacement reference | does not hide the real commit | test_a_replacement_ref_does_not_hide_the_real_commit | edge |
| isolated_config | any run | asks for the isolated configuration | test_the_audit_asks_for_the_isolated_configuration | boundary |
| staged | `--staged` | audits the commit about to be made | test_the_staged_mode_audits_the_commit_about_to_be_made | happy |
| staged_no_message | `--staged` without a message file | audits the staged files only | test_a_staged_run_without_a_message_file_audits_the_staged_files_only | edge |
| nul_in_message | a NUL byte in the staged message | does not hide a token after it | test_a_nul_byte_in_the_staged_message_does_not_hide_a_token_after_it | edge |
| read_only | any run | changes nothing and never fetches | test_the_audit_changes_nothing_and_never_fetches | boundary |

## `default_repo()`, `parse_arguments(argv)`, `read_message`, `exempt_paths`

`parse_arguments`: `--repo` (default the project root), `--data` (default the data file), `--allow-stale`, `--staged`, `--message FILE` (only with `--staged`), `--reveal-paths`; a bad argument or `--message` without `--staged` exits with status 2. `read_message` returns the proposed commit message of a staged run (empty without a file); a file that cannot be read raises `UsageError`. `exempt_paths` gives the data file's repository-relative paths (the default one and, when inside the repository, the one given) that may hold private terms.

Source: docstrings, `tools/history_audit.py:940-987`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | no options | the documented defaults | test_the_arguments_and_their_defaults | happy |
| bad_argument | a bad argument | exit 2 | test_a_bad_argument_gives_exit_status_two | error |
| missing_message | a message file that is missing | a bad argument, status 2 | test_a_missing_message_file_is_a_bad_argument | error |
| data_in_repo | the data file inside the repository | may hold the private terms | test_the_data_file_inside_the_repository_may_hold_the_private_terms, test_a_data_file_inside_the_repository_is_exempt_by_its_relative_path | edge |
| data_outside_repo | a data file outside the repository | only the default path is exempt | test_a_data_file_outside_the_repository_exempts_only_the_default_path | edge |
| message_needs_staged | `--message` without `--staged` | a parser error, status 2 | test_a_bad_argument_gives_exit_status_two | error |

## `audit(arguments)`, `counted(events, count)`, `main(argv=None)`

`audit` loads the data file, checks the repository and the references, streams the history (and the staged changes), collects and matches the findings and renders the report. `counted` yields events and counts the commit starts. `main` returns the exit status: a `UsageError` prints one line and gives 2; an `AuditError`, a snapshot-tool error or an `OSError` prints one line and gives 1; otherwise the report is printed with its status. Run as a script it exits with that status.

Source: docstrings, `tools/history_audit.py:990-1038`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| accepted_clean | accepted entries | the run is clean and they are counted | test_accepted_entries_make_the_run_clean_and_are_counted | happy |
| stale_entry | a stale entry | fails unless stale entries are allowed | test_a_stale_entry_fails_unless_stale_entries_are_allowed | error |
| as_script | run as a script | exits with the status | test_the_module_runs_as_a_script_and_exits_with_the_status | happy |
