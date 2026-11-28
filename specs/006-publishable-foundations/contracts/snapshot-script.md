# Contract: `tools/session_snapshot.py`

Repository tool (constitution 3.0.0: scripts live in `tools/`, are not packages, are never built into the distribution or imported by the framework). Standard library only. Run from the project root:

```text
uv run python tools/session_snapshot.py [--notes FILE] [--repo DIR] [--out-root DIR] [--claude-dir DIR] [--now ISO-TIMESTAMP]
```

The assistant runs it on the owner's words "shut down" (never on its own initiative); the document `docs/session-handoff.md` names it, its place and how to run it.

## Inputs

| Argument | Default | Purpose |
|----------|---------|---------|
| `--notes FILE` | none | One Markdown file with the sections `## decisions`, `## todo`, `## gitlab`, written by the assistant; scanned before any copy, then written to `decisions.md`, `todo.md`, `gitlab.md` inside the partial folder (a missing section becomes "not supplied") |
| `--repo DIR` | the repository root found from the script's own path | The working tree to describe |
| `--out-root DIR` | `<repo>/local/session-state` | Where snapshots go |
| `--claude-dir DIR` | `~/.claude` | Where the plan files and the project memory live |
| `--now TIMESTAMP` | the current UTC time | Fixed timestamp for tests |

## What it writes (layout of `docs/session-handoff.md`)

`<out-root>/<YYYYMMDDTHHMMSSZ>/` (0700) with `RESTORE.md`, `expiring.md`, `git/`, `plan/`, `memory/`, `decisions.md`, `todo.md`, `gitlab.md` (files 0600), and `<out-root>/LATEST` (one line, the folder name, replaced atomically). The conversation transcript is referenced by path only.

## Safety rules

1. **Build aside, scan everything, rename last**: the notes file is read once and scanned before any copy; all files, the notes included, are written into `<timestamp>.partial` (created with `mkdir`, which fails if it exists, and removed in `try/finally` on any exception); the three-pattern scan then runs over the whole partial folder, and only a clean folder is renamed to `<timestamp>`; then `LATEST` is updated. A finding removes the partial folder, prints the file and the pattern name (never the matching text), and exits non-zero. A stale `.partial` folder with the same name is refused.
2. **Patterns**: `session=` plus 20 or more hex characters; `glpat-` plus 10 or more characters; `(?<!sha256:)` followed by 64 or more hex characters (the hashes of `uv.lock`, which appear in patches whenever the lock file changes, are written `sha256:<hex>` and are not tokens).
3. **No overwrite**: an existing `<timestamp>` folder stops the script with a message; nothing is changed. The final name is built from the parsed `--now`, never created before the rename, and checked again immediately before it.
4. **Never read**: `aoc-data/`, `~/.config/glab-cli/`, `.env*`, transcript `.jsonl` files, runner configuration. The script has no default path to them, refuses any input (`--repo`, `--claude-dir`, `--notes`, a copied file) that resolves under `aoc-data/`, `.config/glab-cli`, `.env*` or a `.jsonl` file, and calls only `git`, never `glab`.
5. **Copies**: only regular, non-symlink files (`lstat`, `O_NOFOLLOW`) of at most 1 MiB; outputs are created with `os.open(..., 0o600)`; the out-root is excluded from the untracked copy.
6. **Git**: one helper, `git -C <repo> -c core.fsmonitor=false --no-pager`, `diff --no-ext-diff --no-textconv`, with the `GIT_*` variables removed from the environment; fixed arguments only.
7. **Unreadable input**: a file that should be copied but cannot be read stops the script with the file named and leaves no snapshot.
8. The repository is not changed (no add, commit, push, branch, stash).

## Exit status and output

0 and the snapshot path on success; 1 on a scan finding, an existing folder or an unreadable file, with one line naming the problem; 2 on a bad argument.

## Tests (`tests/tools/session_snapshot/{unit,integration}`)

Unit: the scan (each pattern, no false match on a 40-character commit hash or on a `sha256:`-prefixed hash), timestamp and folder naming, the notes parser, modes, the input refusals, the git helper. Integration, in a temporary git repository with fake plan, memory and notes folders and a fake `HOME` holding a fake `aoc-data/` and glab folder: the layout equals the document's table; `LATEST` points at the new folder; a planted token-like string in a copied file or in the notes file stops the run and leaves no complete snapshot and no partial folder; a `uv.lock` diff does not stop the run; an existing folder is not overwritten and a stale partial folder is refused; a symlink is not followed; the fake data and glab folders are neither read nor copied; the repository is unchanged. The tests call `main()` in-process so that coverage counts `tools/` (gate 90%), plus one subprocess test for the exit status.
