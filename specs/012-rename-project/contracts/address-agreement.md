# Contract: the address tests

Covers FR-001, FR-002, SC-001. One file: `tests/repository/unit/test_project_addresses.py`. All reads come from tracked text through the existing fixtures; no network.

## What is read

| Source | Value |
|--------|-------|
| `pyproject.toml` `[project.urls]` (via `tomllib`) | Homepage, Repository, Changelog, Issues |
| `README.md` | the sentence that begins "The project lives at" and the Git install route |
| `CLAUDE.md` | the line that begins "Remote:" |
| `.claude/gitlab-skill-rules.md` | the remote line (rule 1) |

## Checks

1. **Site group agrees**: Homepage equals Repository; Changelog is the repository address plus the change-log suffix of its host; Issues is the repository address plus the issues suffix of its host; the README sentence and the Git install route name the same repository address. The test does not know which host: it takes the repository address from the project file.
2. **Remote group agrees**: the address in the `Remote:` line of `CLAUDE.md` and the one in the skill rules name the same GitLab project path (`ssh` form or `http` form compared by host and path).
3. **No old address**: no tracked current file contains the old project path (built from pieces in the test). Excluded: every file under `specs/` and `docs/user-acceptance-testing.md`.
4. **Self-tests**: made-up texts show each check failing for a changed member and passing for the right shape (two positive and three negative fixtures per check).
5. **README remote update**: the README shows a remote update command with the new address and does not write the old address (the same search as check 3 covers the second part; a text check covers the first).

## Not checked

The redirect itself (an owner check), the group names, and anything under `specs/`.
