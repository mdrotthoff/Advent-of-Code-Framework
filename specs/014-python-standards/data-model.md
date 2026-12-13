# Data Model: Python Standards, Skills and Cleanup

This feature has no runtime data. The entities below are the things the work creates, checks or tracks; they map to the Key Entities of [spec.md](spec.md).

## Supported version

| Field | Rule |
|---|---|
| version | one of `3.13`, `3.14`, `3.15`; 3.13 is the floor, 3.15 the development default |
| interpreter | installed under `python/` (git-ignored) |
| environment | one per version, under `python/`, never the working copy's `.venv` |
| pipeline jobs | `lint` and `test` once per version; `publish` once |
| coverage folder | `coverage/py313`, `coverage/py314`, `coverage/py315` (git-ignored); gate at least 90% over `src/aoc_framework` and `tools/` |

## Guard

| Field | Rule |
|---|---|
| id | `G-0`, `G-1`, `G-2`, `L-1`, `L-2`, `L-3` |
| input | a tree (a folder set), read-only |
| pass condition | no violation of its rule |
| failure message | names the file, the line where known, and the rule id |
| proof | a mutation: a deliberate violation planted in a copy fails the guard; the real tree passes |
| location | `tests/infrastructure/`, mark `infrastructure` |

Kinds and scope are in [contracts/guards.md](contracts/guards.md). There is no skill-portability guard.

## Standard document

| Field | Rule |
|---|---|
| name | `PYTHON.md`, `LOGGING.md` (new, root), `PYTEST.md` (updated) |
| content | each rule with its reason, an example taken from this repository, and its enforcement (a guard, Ruff, Pyrefly or review) |
| link | `CLAUDE.md` links all three; constitution Principle VI points to the first two with one sentence and restates no rule |

## Skill

| Field | Rule |
|---|---|
| name | `python`, `pytest` |
| layout | an entry file `SKILL.md` and a `references/` folder |
| rule | project-agnostic: no project name, path or rule; an override rule gives the project's documents precedence |
| invocation | the assistant uses it when relevant; `/pytest extract-behavior <path>` runs behavior extraction |
| removed | `extract-python-behavior` |

## Plugin setting

| Field | Rule |
|---|---|
| name | the plugin identifier in `enabledPlugins` of `.claude/settings.json` |
| value | `false` for the nine keys of FR-015 (`ecc@ecc`, `gitlab@anthropic-plugin-directory`, `git-pr-workflows@claude-code-workflows`, `feature-dev@anthropic-plugin-directory`, `unit-testing@claude-code-workflows`, `developer-essentials@claude-code-workflows`, `comprehensive-review@claude-code-workflows`, `python-development@claude-code-workflows` and the new project key `tui-master@claude-plugin-marketplace`), `true` for `modern-python@trailofbits`, `pr-review-toolkit@anthropic-plugin-directory`, `skill-creator@anthropic-plugin-directory` |
| change rule | made in the same branch as the skills (014-001); one restart |

## Finding

| Field | Rule |
|---|---|
| file | repository path |
| rule | the rule id or document section it breaks |
| severity | a short label; not a threshold for fixing (every finding is fixed unless accepted) |
| proposed action | what a fix would be |
| owner decision | `fix`, `accept` (reason required) or `defer` (issue opened) |
| audit | `A0` (baseline), `A1` (re-audit), `A2` (final) |

State: a finding opens at an audit, closes when fixed or accepted; A2 must show none open.

## Branch

| Field | Rule |
|---|---|
| id | `014-NNN-<name>`, NNN from 000 to 018 |
| lifecycle | planned and approved, created by `/gl-branch`, tests first (red step recorded), gate, approved commit, approved merge request, owner merges, `/gl-sync` |
| label | Feature-014 on the merge request |
| retention | never deleted |

## Release

| Field | Rule |
|---|---|
| version | 0.6.0 (MINOR) |
| change log | entry made by `tools/release.py`; names package changes and repository-only changes |
| owner steps | history audit, mirror push, tag, `publish` job, install check on three versions, GitHub Release files |

## Removed-folder allow-list

The only tracked places that may still name `src/aoc` or `src/utils` after branch 014-002 (the single source for SC-006, T028, T033, T105 and the quickstart; T028 confirms it by a search and corrects it here if it differs):

- `tests/tools/history_audit/**` and `tools/history_audit.py`, `tools/history_audit.toml` (the puzzle-path rule and its accepted entry for old commits);
- `tests/infrastructure/test_build_contents.py` (the sdist forbidden list) and `tests/infrastructure/test_coverage_scope.py` (its removed-folders list);
- `tests/infrastructure/test_behavior_files.py` where it matches, and `behavior/tools/history_audit.md`;
- the bare-name probes of `tests/infrastructure/test_three_situations.py`, `FORBIDDEN_TOP_LEVEL` in `tests/aoc_framework/package/scanning.py`, and the wheel-content check;
- `docs/user-acceptance-testing.md` (the history of recipes; edited only by the owner);
- `CHANGELOG.md` (the history of earlier releases);
- `specs/` (earlier specifications as history, and this feature's own folder).
