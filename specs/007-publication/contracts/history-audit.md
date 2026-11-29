# Contract: `tools/history_audit.py`

Covers FR-001 to FR-008 and FR-020. Run only by the owner, never from CI or a background job (spec assumption).

## Command

```text
uv run python -m tools.history_audit [--repo DIR] [--data FILE] [--allow-stale] [--staged [--message FILE]] [--reveal-paths]
```

| Option | Default | Meaning |
|--------|---------|---------|
| `--repo DIR` | the project root (found from the script's own path) | the repository to audit |
| `--data FILE` | `tools/history_audit.toml` under `--repo` | the audit data file |
| `--allow-stale` | off | report a stale accepted entry as `stale (allowed)` and do not fail on it (for a clone that lacks some refs) |
| `--staged` | off | also audit the commit about to be made: the staged changes (`git diff --cached` with the same flags and parser) as one more commit with the id `STAGED`, so the gate sees the commit it guards; the report, ceilings and exit rules are those of a full run |
| `--message FILE` | none | with `--staged`: the proposed commit message in FILE is scanned with the token patterns like any message (a hit is reported as a message finding of `STAGED`) |
| `--reveal-paths` | off | show redacted paths unredacted, for the owner's own terminal only (never in a gate, in CI or in a test of the default report) |

The module form is used because the tool imports `tools.session_snapshot` (the scan patterns and the git helpers are reused, not copied). The audit is meant for the full local clone; `--allow-stale` exists for a clone that lacks refs (a second machine, a deleted local branch).

## What it reads

Only `git` and the data file. Two streamed git commands (never buffered whole), run through the streaming helper `stream_git` that this feature adds to `tools/session_snapshot.py` (same environment with every `GIT_*` variable removed as `run_git`; standard error discarded; the return code checked at the end):

```text
git -C <repo> -c core.fsmonitor=false -c core.quotepath=false -c diff.noprefix=false \
    -c diff.mnemonicPrefix=false -c diff.suppressBlankEmpty=false -c log.showSignature=false \
    -c log.showRoot=true -c core.bigFileThreshold=1g -c diff.submodule=short -c core.pager=cat --no-pager --no-replace-objects \
    log --branches --tags --remotes [HEAD] --diff-merges=dense-combined -p --text --no-color \
    --no-ext-diff --no-textconv --no-renames --src-prefix=a/ --dst-prefix=b/ --abbrev=12 \
    --encoding=UTF-8 --format=%x00C%x20%h%n%B%x00M --
git -C <repo> -c core.pager=cat --no-pager for-each-ref refs/heads refs/tags refs/remotes \
    --format=%(objectname)%00%(objecttype)%00%(contents)%00%00
```

(`-c` is a global option and stands before `log`; after `log` it would mean "combined diff". `HEAD` is added to the revisions only when `git rev-parse -q --verify HEAD` succeeds, so an empty repository or an unborn `HEAD` with other branches does not fail and a detached `HEAD` is still covered; the list always ends with `--` so a working-tree file named `HEAD` is not ambiguous.) The commit id is at least 12 characters (`%h` with `--abbrev=12` is a minimum and grows when a prefix is ambiguous) and is parsed as a whitespace-free token, never by length; the `index` lines of combined hunks ignore `--abbrev` and are not used. The first command lists each commit once: a record starts with a line `NUL C <12-character id>`, the commit message follows and ends at the first NUL (git cannot store a NUL in a message; the terminator is `NUL M`, glued to the text when the message has no trailing newline), then the diff. The second command lists the object id, the type and the message of every branch, tag and remote-tracking ref: every ref is followed to its final object (the full object id and type come from `for-each-ref`; a tag chain is walked with `git cat-file tag <id>`; ref names are never printed); a final object that is not a `commit` (a tag on a blob or a tree, also through a tag of a tag, which `git log` cannot show) is a **hard stop**: exit 1 with one line naming only the object id. Every `tag` object on a chain has its message scanned (walked with `git cat-file`), and a lightweight tag's `contents` is the commit message and is ignored. The audit scans every ref the clone holds and never fetches. It reads no file of the working tree except the data file, never reads `aoc-data/`, `.env*` files or conversation transcripts. `stream_git` prepends `-C <repo>` and `-c core.fsmonitor=false` as `run_git` does (git runs at the repository root), and the audit calls it with `isolate_config=True`, which after removing every `GIT_*` variable adds `GIT_CONFIG_NOSYSTEM=1` (disables `/etc/gitconfig` only, so the result does not depend on the host or the CI image; the user's global configuration is still read, which is what the hostile-config tests exercise).

**Refused up front (exit 1, one line)**: a shallow repository (`git rev-parse --is-shallow-repository` is true) and a partial clone (`extensions.partialClone` or any `remote.*.promisor`), because their history is incomplete (a clean report would be false) and a partial clone would fetch lazily, which contradicts "never fetches". `--allow-stale` does not override this. The pinned options keep the host's own git configuration and replace objects from changing the `a/` and `b/` prefixes, adding or blanking lines, hiding root-commit diffs or re-encoding messages.

Not scanned (stated limits): refs outside branches, tags, remote-tracking refs and `HEAD` (the stash, notes, `refs/pull/*`, `refs/merge-requests/*`, replace refs); detection limits of the shared patterns (a 64-character hexadecimal string inside a `hash = "sha256:…"` lock-file entry is treated as a hash; credential shapes outside the shared list, such as `AKIA` keys, base64, UTF-16 or split strings, are not matched; a private-term match is a plain case-insensitive substring of one line or path, so a variant such as "Rotthoff, David" is missed); puzzle material is recognised by path names only (a puzzle input saved under another name is missed); author names and dates; a message cut at a NUL by a hand-made object (git refuses to create one normally). The staged mode reads the staged changes and the message file only; it never writes either. A very large binary file read with `--text` is one long line held in memory and scanned (accepted: the observed history is a few megabytes). An exact-path entry cannot name a real file whose name contains `[`, `?` or `*` (accepted).

## What it writes

Nothing in the repository, its branches, tags, remotes or configuration. The report goes to standard output and the one-line problem of a refusal to standard error.

## Parsing (research R-01)

- The stream is read as **bytes** and split on `\n` only, then each line is decoded (`splitlines()` would also split on `\r`, `\x0c`, `\x1c` and U+2028 and let a crafted line fake a header). A record starts only at the beginning of a line with `NUL C `; in message state the first NUL ends the message; in diff state NUL bytes are content (a binary hunk), so a fake `NUL C` inside a binary line cannot start a record.
- A diff starts at `diff --git a/P b/P` (or `diff --cc P` for a combined merge diff, which has a single path) and its header lasts until the first `@@`; header lines are never content. The path of a `diff --git` line is the remainder `a/P b/P` (2·len(P)+5 characters; after removing the leading `a/` and the ` b/` separator the two halves are equal because `--no-renames`), with C-style quoting removed (quoted names are quoted per side); the `---` and `+++` lines are a cross-check that tolerates a trailing TAB (added for paths with spaces) and `/dev/null`; a mode-only change or an empty file has only the `diff --git` line. A completely empty line inside a hunk is a blank context line (`diff.suppressBlankEmpty` is pinned off but tolerated).
- Inside a hunk every line that starts with `+` is added text, including a line whose content begins with `++`; `\ No newline at end of file` is ignored. `--text` makes git show binary files as text; they are decoded with `errors="replace"`.
- A merge is shown by `--diff-merges=dense-combined`: only lines that differ from every parent appear. A clean merge shows nothing and a resolution-only secret is found without replaying the side branch. In a combined hunk (`@@@`, or more `@` for more parents) a line is added text only when all of its prefix columns are `+`.
- A commit message is scanned with the three token patterns; so is each annotated-tag message.

## Report (standard output)

```text
<commit> <kind> <path>                          one line per unaccepted finding
<commit> token-like text (message)              a token pattern in a commit message (no path)
tag <12-char tag object id> token-like text (tag message)   a token pattern in an annotated-tag message (no tag name)
over <kind> <path>: <n> occurrences, limit <max>  an accepted entry that covers more than its ceiling
stale <kind> <path>                             one line per stale accepted entry
stale (allowed) <kind> <path>                   the same with --allow-stale
accepted <kind> <path>: <n> of <max> occurrences  one line per accepted entry, always (`<n> occurrences` when unbounded)
audited HEAD <id>                               the commit the audit ran at (the owner records it; T049 compares it with the tag target)
history_audit: <n> commits, <f> findings (token-like text <tok>, secret-bearing path <sec>, puzzle material <puz>, private term <priv>), <acc> accepted occurrences, <s> stale entries
```

`<n>` counts history commits only (the `STAGED` commit is not counted; the equality check against `git rev-list --branches --tags --remotes HEAD --count` applies to full runs and to the history part of a staged run). `<f>` counts the unaccepted findings, message findings included. With `--allow-stale` the summary ends with `(partial: stale entries allowed)`; the gate runs of the tasks never use that option.

Rules:

- No line holds the text that matched, a token, a host name, a name or a user name from the private-term list.
- One function (`display_path`) prints every path on every line type (finding, stale and coverage lines, including an accepted entry's path or pattern): a path is printed only when it matches no private term and no token pattern; otherwise the line shows `<redacted path N>`, with N numbered in order of first appearance across the whole report. Accepted-entry matching always uses the real path. A path is shown with control characters and quotes escaped. With `--reveal-paths` (the owner's own terminal only, so that exact-path entries can be written for such paths) the real path is shown instead of `<redacted path N>`; nothing else changes, and no gate, CI job or test of the default report uses it.
- A message finding can never be accepted: the data file has no way to name a message, so it always fails the audit (exit 1) and stops the feature.
- Private terms are not looked for in commit messages and tag messages (authorship is public by design); only the token patterns are.
- The lines are sorted (kind, path, commit) so two runs on the same history give the same report.

## Exit status

| Status | Meaning |
|--------|---------|
| 0 | no unaccepted finding, no over-limit entry and no stale entry (a stale entry under `--allow-stale` does not count) |
| 1 | at least one unaccepted finding, over-limit entry or stale entry; or git could not be run on the repository, `--repo` is not a repository, the repository is shallow or partial, or a ref points at a non-commit non-tag object (one line on standard error names the problem) |
| 2 | a bad argument, a missing, unreadable or invalid data file (the entry number and the problem are named, never a term) |

A repository with no commit or no ref reports 0 commits and, as every accepted entry is then stale, exits 1 unless `--allow-stale` is given.

## Tests (tests/tools/history_audit, and tests/tools/session_snapshot for the helper)

- Unit: the extended token patterns (each new shape matches, near misses do not: `git@host`, `://host/path`; `hash = "sha256:` + 64 hex is exempt while bare `sha256:` + 64 hex and `hash = "sha256:` + 65 hex are flagged); `--staged` and `--message` (the staged diff and the message file appear as one more commit `STAGED`; a token in the message file is a message finding); `--reveal-paths` (default redacted, the option reveals, nothing else changes); path classification for each kind, including the near misses (`cache/puzzle.py` is not puzzle material, `input` and `a/b/day01.txt` and `puzzle_input_3.dat` and `x.in` are, `.env.example` is not secret-bearing, lock-file `hash = "sha256:…"` entries are not token-like, a path component `local` at any depth is secret-bearing but `local.py` is not); the diff parser on quoted and unusual paths (spaces, tab, quote, non-ASCII, a newline, ` b/` inside a name), a line whose content begins with `++`, binary and non-UTF-8 content, deleted files, mode-only changes, combined merge hunks (all columns `+` versus some) and a very long line; the message scan; the report format, sorting, redaction and the never-text rule; exit statuses and arguments.
- Integration: a temporary repository whose history plants one case of each kind (built at run time: a secret added and then removed; one only on a side branch; one in a commit reachable only from a tag and one only from a remote-tracking ref made with `git update-ref`; one that appears only in a merge resolution; a deleted `.env`; a token in a commit message and in an annotated-tag message; a private term and a token inside a path; a tag on a non-commit object; a symlink; a grafted or shallow history; a repository with no commit; an unborn `HEAD` with other branches; a detached `HEAD`; a working-tree file named `HEAD`; a tag of a tag of a blob (hard stop) and a tag chain whose inner message holds a token (found); the staged mode on a repository with a staged secret file and a staged message; a `--repo` path with spaces; a shallow clone and a partial clone (each refused; made with `file://` URLs, `--is-shallow-repository` asserted first, and the partial-clone configuration `extensions.partialClone` and `remote.origin.promisor` written by hand; both settings are detected); a tag on a blob and on a tree (hard stop); a repo-local `core.bigFileThreshold=1` and a `.gitattributes` with `* -diff` (added lines still found); a global hostile `core.bigFileThreshold` and `diff.submodule`; an entry over its ceiling; a hand-made commit whose message has no trailing newline; a binary line containing `NUL C `; a CR, form feed and U+2028 inside an added line; `suppressBlankEmpty` blank context lines; `<n> commits` equal to `git rev-list --branches --tags --remotes HEAD --count`; a repository whose `origin` points at a closed loopback port (no fetch: no `FETCH_HEAD`, the remote URL unchanged); a token in a message finding that no accepted entry can match), the report with and without accepted entries, a stale entry with and without `--allow-stale`, an invalid, missing, directory or non-UTF-8 data file, the work tree and every reference identical before and after (byte for byte), and a scan of the whole output and of standard error for the planted text. The setup git commands of the fixtures run through a helper in `tests/tools/history_audit/conftest.py` with a controlled environment (fixed `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE`, null global and system config), because the shared `kit` helper strips those variables; the audit process itself runs with `HOME` and `XDG_CONFIG_HOME` pointing to a temporary folder holding a hostile configuration (`diff.noprefix`, `diff.mnemonicPrefix`, `log.showSignature`, `diff.suppressBlankEmpty`, `color.ui=always`, `diff.external`), and a sanity test shows that a plain `git log -p` in that same environment shows the effect of `diff.noprefix` (no `a/` prefix; no external tool is needed), so a mutant that drops or moves a `-c` pin cannot pass vacuously. "Unchanged" means the `for-each-ref` output, `git status` and a work-tree hash (not all of `.git/`).
- `tests/tools/session_snapshot`: tests of `stream_git` using a fake `git` script on a monkeypatched `PATH` with deterministic output and a hard timeout (lines arrive in order, the return code is checked, `GIT_*` is removed, a large standard error does not block it, a failing command raises, leaving the context early terminates the child).
- A differential property test (hypothesis with `derandomize=True`, `deadline=None`, about 10 examples, `print_blob=True`, marked integration; `.hypothesis/` is git-ignored) on generated small repositories (adds, deletes, renames, merges, awkward names): the audit's set of (commit, path) pairs equals `git log --name-only` and its added-line count equals `--numstat`, so an unexpected diff shape cannot silently drop lines or paths.
- A scratch mutation run (not committed; the commit message records the number of mutants, how many survived before the fix and their names) covers each rule, including the `++` line, the redaction, the wildcard refusal, the merge rule and the message scan; a miss is fixed with a test, as for the snapshot and release scripts.
- Coverage of the tool: 100% branch coverage expected; at least 90% required over `src` and `tools`.
