# Working agreements

These rules apply to every task. The constitution takes precedence if anything here conflicts with it (Principle VII covers branches and merge requests; Principle IX is the plan-first rule below).

## 1. Plan first, then approve

This is Principle IX of the constitution. Every task is planned before any file is changed, however small it looks.

1. **Explore read-only.** Read code, run read-only commands, ask clarifying questions.
2. **Write the plan** to the plan file: context (why), the approach, the files involved, the steps, and how it will be verified. Include only the recommended approach.
3. **Get explicit approval** of the plan (ExitPlanMode). If the plan is rejected, revise it and ask again; nothing is edited meanwhile.
4. **Only then implement**, test first (red, then green) as the testing standards require.

While planning, the only file that may be edited is the plan file. If a new request arrives during planning, answer it or add it to the plan; do not edit anything else.

Allowed without a plan: answering questions, and read-only checks (reading files, `git status`, `git log`, running tests or linters without changing files).

## 2. Every commit and merge request is approved separately

Approval of a plan does not carry over. Before each of these, the exact text is shown and an explicit yes is awaited:

- a **commit**: the message and the list of files (staged by path, never `git add -A`);
- a **push** or **merge request**: the title, description, target branch, and the exact commands.

Nothing is committed or pushed unless it was asked for. Hooks are never skipped and nothing is force-pushed.

## 3. Creating a branch

`main` is protected: nobody commits or pushes to it, and all changes reach it through merge requests that the owner merges in the GitLab web UI.

Branch names are `<feature#>-<NNN>-<descriptive-name>`, with both numbers zero-padded to three digits:

- work before any feature starts is feature `000`;
- `NNN` increments for each branch created within or after a feature;
- a branch that develops a feature itself always uses `NNN` = `000` (for example `001-000-multi-user-support`).

**Branches are created only with the project skill `/gl-branch`.** It is user-invoked only, so the owner types it in the session. The command is:

```text
/gl-branch [--develop] [--feature N] <descriptive-name>
```

Worked example (the branch that holds these documents):

```text
/gl-branch --feature 1 documentation
```

The skill reads `.claude/gitlab-skill-rules.md`; stops if the working tree is dirty; runs `git fetch origin` (never with `--prune`); computes the next free name, here `001-001-documentation`; switches to an up-to-date `main` with a fast-forward only pull; shows the computed name and base for approval; and then creates the local branch. It never pushes.

After the work is committed (each commit approved), `/gl-mr` pushes the branch and opens the merge request once the title, description, and target are approved. After the owner merges, `/gl-sync` fast-forwards local `main`.

## 4. Branches are retained

Old branches are never deleted, locally or on the remote, unless the owner explicitly names a branch to delete. Merge requests never use "delete source branch" or `--remove-source-branch`, and `git fetch --prune`, `git remote prune`, `git branch -d/-D`, and `git push --delete` are not used.

## 5. Secrets

Tokens, cookies, `.env` files, puzzle text, and puzzle inputs are never committed, printed, logged, or copied into documents or session snapshots. Runtime data lives in the gitignored `aoc-data/`; machine-local files live in the gitignored `local/`.

## 6. Shutting down a session

When told to shut down or prepare to shut down, follow [session-handoff.md](session-handoff.md).

## 7. Versions

The framework (`advent-of-code-framework`, imported as `aoc_framework`) has one version, `aoc_framework.__version__`, kept in `src/aoc_framework/_about.py` and copied into `[project].version` of `pyproject.toml`.

- Versions are semantic (`MAJOR.MINOR.PATCH`). While the major number is 0, a MINOR bump may break the interface and a PATCH is a fix.
- Each feature is one MINOR release by default; a fix-only release is a PATCH; a MAJOR release must be named. Work that changes nothing in the package (documents, repository tools, tests) makes no release.
- `CHANGELOG.md` records every release, newest first, in the Keep a Changelog layout (`## [X.Y.Z] - YYYY-MM-DD`, then `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` or `### Security` with `- ` bullets). There is no `[Unreleased]` section.
- The bump and the change-log entry are made together, in the feature's close-out merge request, never on their own: the assistant writes the entry's body to a file, you approve it, and `uv run python -m tools.release --summary FILE` (`tools/release.py`) shows the plan as a dry run; `--apply` then writes `_about.py`, `pyproject.toml`, `uv.lock` and `CHANGELOG.md` all or nothing. It never commits, tags or pushes, and it refuses on `main`, with uncommitted changes to tracked files, and when the versions or the change log disagree. The commit and its message are approved as usual.
- A tag `vX.Y.Z` on `main` after the merge is optional; like branches, tags are never deleted.
- Guards fail when the package, the project file and the lock file disagree (V1) and when the newest change-log entry is not the current version (V2). By hand: edit `_about.py` and `pyproject.toml` together, then run `uv lock`, and add the entry.
- A new dependency or a uv bump follows the "Maintaining" block of the README.
