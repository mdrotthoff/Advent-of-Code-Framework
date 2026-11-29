# Data Model: Publication Readiness

## Finding

| Field | Rule |
|-------|------|
| `commit` | the commit id (`%h` with `--abbrev=12`: at least 12 characters, parsed as a whitespace-free token, never by length) of the commit that touched the path, added the line or carries the message; for an annotated-tag message the tag object id; `STAGED` for the commit about to be made (`--staged`) |
| `kind` | one of `token-like text`, `secret-bearing path`, `puzzle material`, `private term` |
| `path` | the repository-relative path of the file; shown with unusual characters escaped, never raw, and as `<redacted path N>` when the path itself matches a private term or a token pattern; absent for a message finding |

A finding never holds the matching text. The same (commit, kind, path) is reported once however many lines match. A path-based kind (`secret-bearing path`, `puzzle material`) is found when the path appears in a commit's diff as added, modified or deleted. `token-like text` and `private term` are found in added lines (a `private term` is also found in a path); `token-like text` is also found in a commit message and in an annotated-tag message (a path-less finding; private terms are not looked for in messages). Merge commits contribute only lines that differ from every parent (`--diff-merges=dense-combined`; a combined hunk line counts when all prefix columns are `+`), so nothing is replayed.

## Kinds and their rules

| Kind | Rule |
|------|------|
| token-like text | `session_snapshot.scan_text` matches an added line, a commit message or an annotated-tag message: a session cookie, a GitLab token (`glpat-`, `glcbt-`, `gldt-`, `glrt-`), a GitHub token (`gh[pousr]_`), a PEM private-key header, a URL with embedded credentials, or a long hexadecimal string that is not the 64-character hash of a `hash = "sha256:…"` lock-file entry |
| secret-bearing path | a path component `aoc-data` or `local` (at any depth); a file name starting `.env` other than `.env.example`; a file named `accounts.json`, `tokens.json` or `users.json` |
| puzzle material | by path only: `src/aoc/y*/day_*.py`; the file names `input`, `input*.txt`, `*.input`, `*.in`, `puzzle_input*` and `day*.txt` at any depth; `*.html` at any depth except under the top-level folders `docs/`, `tests/` and `specs/` |
| private term | a case-insensitive substring of an added line or a path, from the data file's private-term list; the data file's own path is exempt for this kind |

## Audit data file (`tools/history_audit.toml`)

```toml
[[private_term]]
text = "…"        # compared case-insensitively; the owner's published terms only

[[accepted]]
kind = "private term"      # one of the four kinds
path = "docs/**"           # a pattern for `private term` only; an exact path for the other kinds
reason = "…"               # why the owner accepts it; required
max_occurrences = 12       # ceiling on the occurrences the entry covers; required except for a private-term pattern (omitted = unbounded)
```

Validation (an invalid file stops the audit with exit status 2 naming the entry number and the problem, never the term): a `private_term` needs a non-empty `text`; an `accepted` entry needs a known `kind`, a non-empty `path`, a non-empty `reason` and, unless it is a `private term` pattern, a `max_occurrences` integer of at least 1; a `path` with a wildcard (`*`, `?`, `[`) is refused unless the kind is `private term`; a `private term` pattern with a wildcard that matches any one of the probe paths `a`, `a/b`, `a/b/c.txt`, `.hidden`, `src/aoc_framework/a.py`, `x/y/z.json`, `.env`, `aoc-data/x`, `local/x`, `README.md` or `tests/a.py` (so `*`, `**`, `**/*`, `src/**`, `**/*.json` and `tests/**`) is refused, and a private-term finding under `src/aoc_framework/` is never accepted at match time whatever the pattern, and so is a `**` that is not a whole path component (`a**/c`); a `private_term` with an empty or white-space `text` is refused; two identical (kind, path) entries are refused, and so are two private terms equal ignoring case. An *occurrence* is one finding (commit, kind, path) that the entry covers; a second secret line in a commit that is already counted is not counted (a known limit of the ceiling). An `accepted` entry that matches no finding is *stale* and is itself reported; an entry that covers more occurrences than its `max_occurrences` is *over its limit* and fails the audit (only the `over` line is reported for it; its covered findings are not repeated).

## Audit report

| Part | Content |
|------|---------|
| Finding lines | `<commit> <kind> <path>` for each unaccepted finding, sorted by kind, path, commit |
| Message lines | `<commit> token-like text (message)` and `tag <tag object id> token-like text (tag message)`; a message finding can never be accepted |
| Stale lines | `stale <kind> <path>` for each entry that matched nothing (`stale (allowed) …` with `--allow-stale`, which does not fail the run) |
| Over-limit lines | `over <kind> <path>: <n> occurrences, limit <max>` for each entry that covers more than its ceiling |
| Coverage lines | `accepted <kind> <path>: <n> of <max> occurrences` (`<n> occurrences` when unbounded) for each entry, always printed |
| Head line | `audited HEAD <id>` (the commit the audit ran at, for the owner to record) |
| Summary line | (`<n>` counts history commits only; `STAGED` is not counted) `history_audit: <n> commits, <f> findings (token-like text <tok>, secret-bearing path <sec>, puzzle material <puz>, private term <priv>), <acc> accepted occurrences, <s> stale entries` |
| Exit status | 0 no finding, no over-limit entry and no stale entry; 1 at least one of those, or git could not be run, `--repo` is not a repository, the repository is shallow or partial, or a ref points at an object that is neither a commit nor a tag; 2 a bad argument or a missing or invalid data file |

## Package metadata

| Field | Value |
|-------|-------|
| Name, Version | `advent-of-code-framework`, the version of `_about.py` |
| Summary | unchanged |
| Author, Author-email | `David Rotthoff`, and `David Rotthoff <the owner's email address>` (the email is not private data) |
| Keywords | `advent-of-code`, `aocd`, and a few more fixed in the contract |
| Classifiers | `Operating System :: POSIX`, `Programming Language :: Python :: 3.15` |
| License | the SPDX expression `MIT` and the file `LICENSE` (no `License ::` classifier) |
| Project-URL | Homepage, Repository, Changelog, Issues, all at the GitLab project |
| Long description | `README.md`, `text/markdown` |
| sdist files | `PKG-INFO`, `pyproject.toml`, `pyproject.toml.orig`, `LICENSE`, `README.md`, `src/aoc_framework/**` |
| wheel files | `aoc_framework/**` and the `.dist-info` folder |

## Publish job

| Field | Value |
|-------|-------|
| Stage | `publish`, after `test` |
| Offered when | the pipeline is for the default branch (`main`) and is not a scheduled one; never in merge request or tag pipelines |
| Starts | only when the owner starts it (`when: manual`); `allow_failure: true` so it never blocks a merge |
| Ties | `needs: ["lint", "test"]`; `resource_group: publish`; the registry check fails unless `CI_COMMIT_SHA` is the tip of the default branch |
| Probe | a second manual job `registry_probe` with the same rules runs `python -m tools.registry_check --probe` (list only, no upload) so the owner can prove the list permission before the release; if the job token may not list, the owner sets the protected, masked variable `REGISTRY_CHECK_TOKEN` (a read-only project token created in the CI settings; the CI file only references it) and the check sends it as `PRIVATE-TOKEN` instead |
| Steps | build; registry check; upload |
| Credential | GitLab's job credential, set on the `uv publish` line only as `UV_PUBLISH_USERNAME=gitlab-ci-token` and `UV_PUBLISH_PASSWORD="$CI_JOB_TOKEN"`; never in a file or in job `variables`, never echoed |

## Registry check result

| Outcome | Exit status | Message |
|---------|-------------|---------|
| 200 and no listed entry has both this package's normalised name and this exact version | 0 | `registry_check: <name> <version> is not in the registry` |
| 200 and a listed entry has both this package's normalised name and this exact version | 1 | `registry_check: <name> <version> is already in the registry; nothing was uploaded` |
| no usable answer (a status other than 200, a network error, a non-JSON body, a redirect, a listed entry without a `name` or `version` field, more pages than the fixed limit) | 1 | `registry_check: cannot check the registry (<status or reason>); nothing was uploaded` |
| the commit is not the tip of the default branch (`--require-tip`, on in CI) | 1 | `registry_check: this commit is not the tip of <branch>; nothing was uploaded` |
| `--probe`: list allowed | 0 | `registry_check: list allowed (<n> packages)` |
| `--probe`: list refused or unusable | 1 | `registry_check: list not allowed or unusable (<status or reason>)` |
| bad argument | 2 | usage text |

The token never appears in any message; the repository URL (which carries a token in CI) is never printed.

## Release

A release is a version, a change-log entry and a lock file that agree (feature 006 and the release tooling): 0.4.0 at the close-out of this feature, made by `tools/release.py`.
