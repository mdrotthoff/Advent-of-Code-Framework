# Contract: `tools/history_audit.toml`

Covers FR-006. The one reviewed, committed file that holds the private terms and the accepted findings. Nothing is accepted anywhere else.

## Shape

```toml
# Terms the owner already publishes; never a secret.
[[private_term]]
text  = "…"

# One entry per accepted finding group, with a reason.
[[accepted]]
kind   = "private term"
path   = "docs/**"
reason = "the host name is the documented address of the project's own GitLab"
# max_occurrences is optional for a private-term pattern: omitted means unbounded

[[accepted]]
kind   = "puzzle material"
path   = "src/aoc/y2025/day_01.py"
reason = "the owner read the file: it holds a solution only, no puzzle text or input"
max_occurrences = 2
```

## Path patterns

A `path` is matched against the repository-relative path with `PurePosixPath.full_match` semantics: `*` matches within one folder, `**` matches any number of folders, a pattern with no `/` matches the file name in the top folder only. Patterns are case-sensitive. Examples: `docs/**` matches every path under `docs/` and not the path `docs` itself; `docs/**/x.md` matches `docs/x.md` and `docs/a/x.md`; `*.md` matches `README.md` and not `docs/a.md`.

**A ceiling for every exact entry**: an entry of kind `token-like text`, `secret-bearing path` or `puzzle material` must carry `max_occurrences` (an integer of at least 1, set from the count the owner reviewed); an entry of kind `private term` may omit it (a pattern such as `docs/**` legitimately grows, and omitting means unbounded). An *occurrence* is one finding (commit, kind, path) that the entry covers (a second secret line in a commit that is already counted is not counted: a known limit of the ceiling). The audit fails with `over <kind> <path>: <n> occurrences, limit <max>` when an entry covers more occurrences than its ceiling (only that line is reported for the entry; its covered findings are not repeated), so a secret or puzzle text added later at an accepted path is never accepted silently.

**Wildcards are for one kind only**: an entry of kind `private term` may use a pattern; an entry of kind `token-like text`, `secret-bearing path` or `puzzle material` must name one exact path with no `*`, `?` or `[`, so that a future secret under a broad pattern is never silently accepted.

## Refusals (exit status 2, one line naming the entry number and the problem, never the text of a term)

- an `accepted` entry without a known `kind` (`token-like text`, `secret-bearing path`, `puzzle material`, `private term`), without a `path`, or with an empty or missing `reason`;
- a `path` with a wildcard on an entry whose kind is not `private term`;
- an entry of kind `token-like text`, `secret-bearing path` or `puzzle material` without a `max_occurrences` of at least 1, or a `max_occurrences` that is not an integer;
- a `private term` pattern with a wildcard that matches **any** of the probe paths `a`, `a/b`, `a/b/c.txt`, `.hidden`, `src/aoc_framework/a.py`, `x/y/z.json`, `.env`, `aoc-data/x`, `local/x`, `README.md` or `tests/a.py` (so `*`, `**`, `**/*`, `src/**`, `**/*.json` and `tests/**` are refused: `*` matches `a`, `**` matches all of them, and the framework's own source is never accepted for private terms), and a `**` that is not a whole path component (`a**/c`);
- (at match time, not at load time) a private-term finding under `src/aoc_framework/` is never accepted whatever pattern matches it: it is always reported, so a pattern that merely misses the probe (for example `src/aoc_framework/_*.py`) cannot hide a term in the shipped package;
- two `accepted` entries with the same `kind` and `path`;
- a `private_term` without `text`, with `text` empty or only white space, or two terms equal ignoring case;
- a file that is not valid TOML or not valid UTF-8, a path that is a directory, or an unknown top-level key.

## Stale entries

An `accepted` entry that matched no finding in the audited history is *stale* and is reported (exit status 1), so the file never keeps an exception nobody needs; with `--allow-stale` it is reported as `stale (allowed)` and does not fail the run. The report also prints how many occurrences each entry covered (`<n> of <max>`). The audit is meant for the full local clone.

## Own path

The data file lists the private terms, so its own path is exempt from the `private term` kind only; every other kind still applies to it. "Its own path" is the repo-relative path of `--data` when that file lies inside `--repo`, plus the fixed default `tools/history_audit.toml` (a test uses a copy elsewhere).

## Messages

A token pattern in a commit or annotated-tag message can never be accepted: an entry names a path and a message finding has none, so the data file has no way to name it. Such a finding always fails the audit and stops the feature.

## Scope of an accepted private-term pattern

The remaining private terms (the host name, the full name, the user name) are authorship and an address, so an accepted private-term pattern accepts all of them under that pattern (there is no per-term field); the owner's review rule asks for each pattern separately.

## Review rule

Each entry is added only after the owner has read the audit report for it and agreed, one entry at a time (slice C, and a later slice for a finding that an earlier slice of the feature introduced); the owner uses `--reveal-paths` in their own terminal when a path is redacted, so that the exact path can be written. A reason is a sentence that says why the occurrence is acceptable to publish; the assistant proposes it and the owner approves it. The reason for an entry of kind `puzzle material` must say that the owner read the file and that it holds no puzzle text or input.

## Tests

Unit tests for the loader (valid file; each refusal, including the missing or non-integer ceiling and `a**/c`; an entry over its ceiling; the probe-path rule with `*`, `**`, `**/*` and `docs/**`; the exact-path rule for the other three kinds; duplicates; unknown keys; empty terms; non-UTF-8 and directory; messages without terms; the glob examples above); `tests/repository/unit/test_audit_data_file.py` checks that the real file is valid under the loader, that every reason is a non-empty sentence, that a `puzzle material` reason mentions that the file was read, and that no two entries are identical. It does not run the audit on the history: a shallow CI clone has no remote-tracking branches and a truncated history, so entries would look stale, and every local commit would depend on the previous history. The real-history run is a gate task of the owner's review (slice C, the gates of the later slices and the close-out), run locally. Before each commit the audit runs with `--staged --message FILE` (the history plus the commit about to be made), so a finding that a commit would introduce is accepted in that same commit; after the merge the owner runs it on `main` over the whole history.
