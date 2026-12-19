# `tools/release_files.py`

Copies a published version's files from the project's package registry for its GitHub Release, and checks the release. It is run from the project root, by hand, after the manual `publish` job and the install check (never from CI). `prepare` reads the registry's simple index, picks exactly one wheel and one source distribution of the version, downloads them, checks each sha256 against the index and the version inside the wheel, requires the tag `vX.Y.Z` on the remote, writes the change-log entry as `notes.md` and prints the upload command; it uploads, tags and pushes nothing. `verify` reads GitHub's public answer for the release of the tag and checks it holds exactly the two files with the same names and sha256 as the local copies. Both read anonymously: no token is read, sent or printed. Exit status: 0 success, 1 a refusal or a mismatch (one line names each problem), 2 a bad argument.

## `GITHUB_HOST` `(constant)`

Source: `tools/release_files.py:58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | only `github.com` addresses are repositories | test_repository_slug_refuses_what_is_not_a_github_repository | boundary |

## `VERSION_TEXT` `(constant)`

Source: `tools/release_files.py:61`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a version is exactly `X.Y.Z` | test_a_bad_argument_exits_with_two | boundary |

## `PREFIX` `(constant)`

Source: `tools/release_files.py:63`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | every message starts with `release_files: ` | test_prepare_downloads_checks_and_prints_the_upload_command | boundary |

## `TIMEOUT` `(constant)`

Source: `tools/release_files.py:57`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the request timeout (30 s), the default GitHub API address, the descriptive client name, and the start of a change-log entry | test_verify_accepts_a_release_with_the_same_two_files | boundary |

## `GITHUB_API` `(constant)`

Source: `tools/release_files.py:59`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the request timeout (30 s), the default GitHub API address, the descriptive client name, and the start of a change-log entry | test_verify_accepts_a_release_with_the_same_two_files | boundary |

## `USER_AGENT` `(constant)`

Source: `tools/release_files.py:60`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the request timeout (30 s), the default GitHub API address, the descriptive client name, and the start of a change-log entry | test_verify_accepts_a_release_with_the_same_two_files | boundary |

## `NEXT_ENTRY` `(constant)`

Source: `tools/release_files.py:62`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the request timeout (30 s), the default GitHub API address, the descriptive client name, and the start of a change-log entry | test_verify_accepts_a_release_with_the_same_two_files | boundary |

## `ReleaseFilesError`

A problem that stops the tool (exit status 1); its text names the problem.

Source: `tools/release_files.py:66-67`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| stops_tool | any refusal | one line with the prefix, status 1 | test_prepare_refuses_an_unreachable_index | error |

## `Link(name, url, sha256)`

One file of the simple index; a frozen value. Index pages are read by a small anchor parser (`_AnchorParser`) that collects each anchor's address and text.

Source: docstring of `Link`, `tools/release_files.py:70-76`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| anchors | anchors on a page | each address and text is collected | test_parse_index_resolves_links_and_reads_the_hash | happy |

## `file_stem(name)` and `page_name(name)`

The distribution name as file names spell it (`a_b_c`) and as the simple index spells it (`a-b-c`), lower case.

Source: `tools/release_files.py:106-113`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| spellings | a name with `-`, `_` or `.` | the underscore and the hyphen forms | test_dist_names_follow_the_packaging_rules | happy |

## `parse_index(html, page_url)`

Returns the links of a simple index page, addresses made absolute; the `#sha256=` fragment gives the hash, a link without one keeps an empty hash, anchors without an address are ignored.

Source: docstring of `parse_index`, `tools/release_files.py:116-129`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| resolved | relative links with a hash fragment | absolute addresses and the hash | test_parse_index_resolves_links_and_reads_the_hash | happy |
| no_hash | a link without a hash | an empty hash | test_parse_index_keeps_a_link_without_a_hash_with_an_empty_hash | edge |
| no_address | an anchor without an address | ignored | test_parse_index_ignores_anchors_without_an_address | edge |

## `select_files(links, name, version)`

Returns the one wheel and the one source distribution of the version; exactly one of each is required and each needs a sha256.

Source: docstring of `select_files`, `tools/release_files.py:132-156`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| picked | links of several versions | the wheel and sdist of the version | test_select_files_picks_the_wheel_and_sdist_of_the_version | happy |
| not_exactly_one | none or several of either | `ReleaseFilesError` naming the count | test_select_files_needs_exactly_one_of_each | error |
| no_hash | a link without a hash | `ReleaseFilesError` "no sha256 on the index" | test_select_files_needs_a_hash_on_each_link | error |

## `wheel_version(data)`

Returns the version named by the wheel's `METADATA`; a wheel without exactly one METADATA file, or not a zip archive, raises `ReleaseFilesError`.

Source: docstring of `wheel_version`, `tools/release_files.py:159-176`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| metadata | a wheel | its version | test_wheel_version_reads_the_metadata | happy |
| broken | not a zip archive | `ReleaseFilesError` | test_wheel_version_rejects_a_broken_wheel | error |
| no_single_metadata | no or several METADATA files | `ReleaseFilesError` | test_wheel_version_rejects_a_broken_wheel, test_wheel_version_rejects_a_wheel_with_several_metadata_files | error |

## `changelog_entry(text, version)`

Returns the body of the `## [version]` entry up to the next entry (or to the end for the last one), with a single final newline; an unknown version raises `ReleaseFilesError`.

Source: docstring of `changelog_entry`, `tools/release_files.py:179-195`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| body | a version with a later entry | the body of that entry | test_changelog_entry_returns_the_body_of_the_version | happy |
| last_entry | the last version | runs to the end | test_changelog_entry_of_the_last_version_runs_to_the_end | edge |
| unknown | a version without an entry | `ReleaseFilesError` | test_changelog_entry_of_an_unknown_version_is_refused | error |

## `repository_slug(url)`

Returns `owner/name` of an https GitHub repository address (a `.git` suffix is dropped); anything else raises `ReleaseFilesError`.

Source: docstring of `repository_slug`, `tools/release_files.py:198-209`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| slug | a GitHub address | `owner/name` | test_repository_slug_reads_owner_and_name | happy |
| refused | another host, scheme or path shape | `ReleaseFilesError` | test_repository_slug_refuses_what_is_not_a_github_repository | error |
| no_repository | a project file without a repository address | refused | test_a_project_file_without_a_github_repository_is_refused | error |

## `upload_command(version, slug, notes, files)`

Returns the upload command: `gh release create vX.Y.Z --repo slug --verify-tag --title vX.Y.Z --notes-file notes files…`, an existing tag only and nothing replaced.

Source: docstring of `upload_command`, `tools/release_files.py:212-230`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| command | a version, slug, notes and files | the command with `--verify-tag` and no replacement flag | test_upload_command_verifies_the_tag_and_never_replaces | happy |

## `release_problems(release, local, fetch)`

Returns one line per difference between the release and the local files: a file missing on the release, a changed sha256, or an extra asset ("not a release file"); an answer without assets counts every file as missing.

Source: docstring of `release_problems`, `tools/release_files.py:233-250`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| match | the same names and hashes | no problem | test_release_problems_is_empty_when_names_and_hashes_match | happy |
| differences | a changed, a missing and an extra asset | one line each | test_release_problems_reports_a_changed_a_missing_and_an_extra_asset | error |
| no_assets | an answer without assets | every file reported missing | test_release_problems_reports_an_answer_without_assets | edge |

## `fetch(url)`

Returns the body of an anonymous GET (http or https only); another scheme or a network failure raises `ReleaseFilesError` showing the address without its query and the error's class name.

Source: docstring of `fetch`, `tools/release_files.py:253-273`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| not_http | an address that is not http | `ReleaseFilesError` | test_fetch_refuses_an_address_that_is_not_http | error |
| unreachable | an unreachable address | `ReleaseFilesError` with the class name | test_prepare_refuses_an_unreachable_index | error |

## `read_project(repo)`, `tag_on_remote(repo, remote, tag)`, `out_dir(arguments)`

`read_project` returns the distribution name and the GitHub `owner/name` from the project file's repository address. `tag_on_remote` tells whether the remote lists the tag (read-only `git ls-remote`); a remote that does not answer within `TIMEOUT` counts as not listing it. `out_dir` gives the folder of the version's files: `--out` if given, else `local/release-files/<version>` under the repository.

Source: `tools/release_files.py:276-315`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| tag_missing | a tag not on the remote | `prepare` refuses | test_prepare_refuses_when_the_tag_is_not_on_origin | error |
| remote_hangs | `git ls-remote` runs past `TIMEOUT` | `False`, without waiting for it to end | test_a_hanging_ls_remote_counts_as_a_tag_that_is_not_listed | edge |
| given_folder | `--out` | files are written there | test_prepare_writes_to_the_given_folder | happy |
| default_folder | no `--out` | `local/release-files/<version>` | test_prepare_downloads_checks_and_prints_the_upload_command | happy |

## `prepare(arguments)`

Downloads the two files from the index, checks each sha256 and the wheel's version, requires the tag on the remote, writes the files and `notes.md` into the folder, and prints the upload command (status 0); nothing is uploaded.

Source: docstring of `prepare`, `tools/release_files.py:318-364`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| success | a good index and tag | prints the match line and the command, status 0 | files and notes written | test_prepare_downloads_checks_and_prints_the_upload_command | happy |
| hash_differs | a file whose hash differs | refused "sha256 differs from the index" | none | test_prepare_refuses_a_file_whose_hash_differs | error |
| other_version | a wheel naming another version | refused | none | test_prepare_refuses_a_wheel_of_another_version | error |
| no_tag | the tag is not on the remote | refused | none | test_prepare_refuses_when_the_tag_is_not_on_origin | error |
| unreachable_index | an unreachable index | refused | none | test_prepare_refuses_an_unreachable_index | error |

## `local_files(folder, name, version)`

Returns `{file name: sha256}` of the wheel and sdist that `prepare` left; anything but exactly one of each raises `ReleaseFilesError` ("run prepare first").

Source: docstring of `local_files`, `tools/release_files.py:367-381`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| present | the files of prepare | their names and sha256 | test_verify_accepts_a_release_with_the_same_two_files | happy |
| absent | no files | `ReleaseFilesError` | test_verify_needs_the_files_of_prepare | error |

## `verify(arguments)`

Compares the GitHub Release of the tag with the local files: status 0 and one line when it holds exactly the two registry files; status 1 and one line per problem otherwise; an answer that is not JSON or not a release raises `ReleaseFilesError`.

Source: docstring of `verify`, `tools/release_files.py:384-412`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| same_files | a release with the same two files | status 0 | test_verify_accepts_a_release_with_the_same_two_files | happy |
| differences | differences | each reported, status 1 | test_verify_reports_each_difference | error |
| no_local_files | prepare not run | refused | test_verify_needs_the_files_of_prepare | error |
| no_release | no release for the tag | reported | test_verify_reports_a_missing_release | error |
| not_a_release | an answer that is not a release | refused | test_verify_refuses_an_answer_that_is_not_a_release | error |
| not_json | an answer that is not JSON | `ReleaseFilesError` | test_verify_refuses_an_answer_that_is_not_a_release | error |

## `version_argument(text)` and `parse_arguments(argv)`

`version_argument` accepts only `X.Y.Z`. The command line has two commands: `prepare` (`--version`, `--index`, `--repo` default `.`, `--out`, `--remote` default `origin`) and `verify` (`--version`, `--repo`, `--out`, `--github-api`); a bad argument exits with status 2.

Source: `tools/release_files.py:415-443`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| bad_argument | a bad version or option | status 2 | test_a_bad_argument_exits_with_two | error |

## `main(argv=None)`

Runs `prepare` or `verify` and returns the exit status (0, 1 or 2); a `ReleaseFilesError` prints one line (with "; nothing to upload" for `prepare`) and gives status 1. Run as a script it exits with that status.

Source: docstring of `main`, `tools/release_files.py:446-459`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| refusal | a refusal of prepare | the line ends "; nothing to upload", status 1 | test_prepare_refuses_a_file_whose_hash_differs | error |
| as_script | run as a script | exits with the status | test_the_module_can_run_as_a_script | happy |
| bad_argument | a bad argument | status 2 | test_a_bad_argument_exits_with_two | error |
