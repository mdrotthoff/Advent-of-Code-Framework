# Contract: plugin settings and the single restart

File: `.claude/settings.json` (tracked). `.claude/settings.local.json` is not touched.

| Plugin | Value |
|---|---|
| `ecc@ecc` | false |
| `gitlab@anthropic-plugin-directory` | false |
| `git-pr-workflows@claude-code-workflows` | false |
| `feature-dev@anthropic-plugin-directory` | false |
| `unit-testing@claude-code-workflows` | false |
| `developer-essentials@claude-code-workflows` | false |
| `comprehensive-review@claude-code-workflows` | false |
| `tui-master@claude-plugin-marketplace` | false (a new key; a project setting overrides the user scope) |
| `python-development@claude-code-workflows` | false (same change as the `python` skill) |
| `modern-python@trailofbits` | true (its `uv` PATH shim) |
| `pr-review-toolkit@anthropic-plugin-directory` | true |
| `skill-creator@anthropic-plugin-directory` | true |

Entries are set to `false`, not deleted, so the choice is visible and reversible: setting one back to `true` needs one restart.

## Order in branch 014-001

1. Guards and tests that named the old skill change first (red).
2. The skill files, the removal and the document edits are written.
3. The plugin switches are written, after every file change is on disk.
4. The gate runs.
5. VS Code (or the Claude Code session) is restarted once.
6. Verified after the restart: the skill list shows `python` and `pytest` and not `extract-python-behavior`; no agent, skill or command of a disabled plugin is listed; the MCP failure notices for `ecc` and `gitlab` are gone; `modern-python`'s shim answers a bare `python` call with the `uv` suggestion; `uv run pytest -m infrastructure` is green.
7. Commit and merge request as usual.

## Recovery

- Before the commit: `git restore .claude/settings.json` and one restart bring the old plugin set back.
- After the merge: a revert merge request restores it (one restart).
- If a skill does not load after the restart: check the skill list and its load errors; the old skill stays in git history.
- Smoke check after the restart: `git status` works, and the owner runs `/gl-ci` once. T024 records which behavior the disabled plugins supplied (hooks, MCP servers) and confirms the `gl-*` skills use only `glab`.

`CLAUDE.md` names the enabled plugins and why. Connectors that come from the claude.ai account (design, Atlassian type) are not in these files; the owner may disable them in the connector settings.
