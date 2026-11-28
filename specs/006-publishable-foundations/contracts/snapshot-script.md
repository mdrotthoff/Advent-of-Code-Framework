# Contract: `tools/session_snapshot.py`

Repository tool (constitution 3.0.0: scripts live in `tools/`, are not packages, are never built into the distribution or imported by the framework). Standard library only. Run from the project root:

```text
uv run python tools/session_snapshot.py [--notes FILE] [--repo DIR] [--out-root DIR] [--claude-dir DIR] [--now ISO-TIMESTAMP]
```

The assistant runs it on the owner's words "shut down" (never on its own initiative); the document `docs/session-handoff.md` names it, its place and how to run it.

## Inputs

| Argument | Default | Purpose |
|----------|---------|---------|
| `--notes FILE` | none | One Markdown file with the sections `## decisions`, `## todo`, `## gitlab`, written by the assistant; copied to `decisions.md`, `todo.md`, `gitlab.md` after the scan (a missing section becomes "not supplied") |
| `--repo DIR` | the repository root found from the script's own path | The working tree to describe |
| `--out-root DIR` | `<repo>/local/session-state` | Where snapshots go |
| `--claude-dir DIR` | `~/.claude` | Where the plan files and the project memory live |
| `--now TIMESTAMP` | the current UTC time | Fixed timestamp for tests |

## What it writes (layout of `docs/session-handoff.md`)

`<out-root>/<YYYYMMDDTHHMMSSZ>/` (0700) with `RESTORE.md`, `expiring.md`, `git/`, `plan/`, `memory/`, `decisions.md`, `todo.md`, `gitlab.md` (files 0600), and `<out-root>/LATEST` (one line, the folder name, replaced atomically). The conversation transcript is referenced by path only.

## Safety rules

1. **Build aside, rename last**: files go into `<timestamp>.partial` (0700), the three-pattern scan runs over it, and only a clean folder is renamed to `<timestamp>`; then `LATEST` is updated. A finding removes the partial folder, prints the file and the pattern name (never the matching text), and exits non-zero.
2. **Patterns**: `session=` plus 20 or more hex characters; `glpat-` plus 10 or more characters; 64 or more hex characters.
3. **No overwrite**: an existing `<timestamp>` folder stops the script with a message; nothing is changed.
4. **Never read**: `aoc-data/`, `~/.config/glab-cli/`, `.env*`, transcript `.jsonl` files, runner configuration. The script has no path to them and calls only `git` (fixed arguments), never `glab`.
5. **Unreadable input**: a file that should be copied but cannot be read stops the script with the file named and leaves no snapshot.
6. The repository is not changed (no add, commit, push, branch, stash).

## Exit status and output

0 and the snapshot path on success; 1 on a scan finding, an existing folder or an unreadable file, with one line naming the problem; 2 on a bad argument.

## Tests (`tests/tools/session_snapshot/{unit,integration}`)

Unit: the scan (each pattern, no false match on a 40-character commit hash), timestamp and folder naming, the notes parser, modes. Integration, in a temporary git repository with fake plan, memory and notes folders and a fake `HOME` holding a fake `aoc-data/` and glab folder: the layout equals the document's table; `LATEST` points at the new folder; a planted token-like string stops the run and leaves no complete snapshot; an existing folder is not overwritten; the fake data and glab folders are neither read nor copied; the repository is unchanged. Coverage counts `tools/` (gate 90%).
