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

`main` is protected: nobody commits or pushes to it, and all changes reach it through merge requests that the owner merges in the GitLab web UI (the GitHub mirror only copies `origin/main`, section 7).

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
- The bump and the change-log entry are made together, in the feature's close-out merge request, never on their own: the assistant writes the entry's body to a file, you approve it, and `uv run python -m tools.release --summary FILE` (`tools/release.py`) shows the plan as a dry run; `--apply` then writes `_about.py`, `pyproject.toml`, `uv.lock` (only the `version` line of the project's own entry; nothing is resolved) and `CHANGELOG.md` all or nothing, and confirms with `uv lock --check --offline` that the lock still matches. It never commits, tags or pushes, and it refuses on `main`, with uncommitted changes to tracked files, and when the versions or the change log disagree. The commit and its message are approved as usual.
- Guards fail when the package, the project file and the lock file disagree (V1) and when the newest change-log entry is not the current version (V2). By hand: edit `_about.py` and `pyproject.toml` together, then run `uv lock`, and add the entry.
- The supported Python versions are those of constitution Principle II (3.13, 3.14, 3.15). CI runs `lint` and `test` once per version, and `publish` needs every one of them. Changing the supported range is a MINOR release.
- A new dependency or a uv bump follows the "Maintaining" block of the README.

### Release and publishing flow

Distributions are published only to this project's own GitLab package registry. The code and the tags are also pushed to the public GitHub repository (remote `github`), a read-only mirror; GitLab stays the only place where changes are made. TODO-011 and TODO-012 were done by feature 012. A published version is never overwritten.

1. In the feature's close-out merge request the assistant writes the entry body to a file; you approve it; `python -m tools.release --summary FILE` is run as a dry run, then with `--apply` (see above). The close-out merge request is merged by you.
2. On `main` after the merge you run `uv run python -m tools.history_audit` (read-only, in your own terminal, never from CI): the status must be 0 before anything is published. Record the `audited HEAD` line.
3. You create the tag `vX.Y.Z` on `main` as a lightweight tag with no message; its target must equal the audited HEAD. The tag is optional for the registry and needed for the Git route; like branches, tags are never deleted. You push the tag to `origin`.
4. You run the audit again (status 0; a tag adds no content); then `main` and the new tag are pushed to `github` as described in "Mirror push to GitHub" below.
5. In the GitLab pipeline for `main` you start the manual `publish` job. It needs the passed `lint` and `test` jobs, builds, checks that the commit is the tip of `main` and that the version is not already in the registry (`tools/registry_check.py`), and uploads the wheel and the source distribution with the job token. `registry_probe` is the read-only variant that only lists the registry.
6. You install the version in a fresh environment (README, "Installing") and import `aoc_framework`; starting the job a second time must fail at the registry check. The install needs no credentials because you set the package registry access level to public in the GitLab UI (the assistant never changes project settings); if it is switched back, installs need credentials again.
7. The release files: `uv run python -m tools.release_files prepare --version X.Y.Z --index <the registry index of the README's "Installing">` copies the version's wheel and source distribution from the registry, checks their sha256 and writes the notes; the printed `gh release create vX.Y.Z … --verify-tag` runs after your approval (by the assistant with your logged-in `gh`, or by you); then `uv run python -m tools.release_files verify --version X.Y.Z` must report the two registry files (see "GitHub release files" below).
8. If a run fails after the wheel but before the source distribution is uploaded, the version is already listed and the check blocks every rerun: delete the uploaded file on the project's package registry page in GitLab, then start the job again.

`CHANGELOG.md` stays out of the source distribution and is linked by address from the project URLs; the source distribution holds the README. Version 0.3.0 was published by the first manual run of the job, before this flow was written down; the next release is 0.4.0.

### Mirror push to GitHub

The `github` remote is a public, read-only copy of the code and the tags; it never receives a distribution and nothing is changed there. Every push is a hand-run action: the exact commands are shown and approved first, then the assistant runs them on that approval, or you run them in your own terminal. It is never done by a `gl-*` skill or by CI.

Preconditions, all of them, in this order:

1. The public GitHub repository exists (created by you) and the `github` remote was added with one approved `git remote add github <address>`; `origin` is unchanged.
2. `git fetch origin --tags` has been run (never with `--prune`), and `main` equals `origin/main`.
3. `uv run python -m tools.history_audit` exits 0 on `main` after that fetch; the `audited HEAD` line is recorded and equals `git rev-parse --short=12 main`. A finding stops the push.
4. Your credentials come from your own environment (an SSH agent or a credential helper); no token, password or user name appears in a command, a file or a log.

First push (every branch and tag that GitLab has): the branch names come from `git ls-remote --heads origin` and are shown to you first; each is pushed with `git push github refs/remotes/origin/<name>:refs/heads/<name>`. The tags come from `git ls-remote --tags origin` (without the peeled `^{}` lines); each is pushed with `git push github refs/tags/<tag>:refs/tags/<tag>`. A branch or tag that exists only in the local clone is never pushed.

Later pushes, after each merge and `/gl-sync`, with the preconditions repeated: `git push github refs/remotes/origin/main:refs/heads/main`, and each new tag (one that `git ls-remote --tags origin` lists and `git ls-remote --tags github` does not) as above. Another branch only when you ask.

Exception for feature 013 (the testing standard): its 24 merge requests change documents, tests and configuration only and make no release, so `main` is mirrored once, at its close-out, after the owner's full-history audit exits 0 (the owner also runs that audit once after the BDD move as a checkpoint). Work that is not part of feature 013, such as a release or a fix, is mirrored by its own approved push as above.

Exception for feature 014 (Python standards, skills and cleanup): its merge requests are mostly documents, tests, configuration and code cleanup, so `main` is not mirrored after each merge. `main` is mirrored once, at its close-out (T101), after the owner's full-history audit exits 0 and the release 0.6.0 steps are ready. A fix or release outside feature 014 is branched from the last release tag, mirrored by its own approved push as above, and then merged back into `main`.

Never: `--force`, `--force-with-lease`, a refspec that begins with `+`, an empty source (which deletes), `--delete`, `--mirror`, `--prune`, `--all`, `--follow-tags` with unaudited tags, or a push to `origin` from this procedure. A refusal (non-fast-forward, protection, missing permission) is reported and the push is planned again; nothing is forced.

After a push: `git ls-remote github refs/heads/main` equals `git rev-parse origin/main`, every tag that `git ls-remote --tags github` lists also exists on `origin`, and after the first push every tag of `origin` is on `github`. The result is recorded from your report.

Recovery: a failed push leaves GitLab unchanged. A wrong push (for example a branch that should not be public) is your decision on the GitHub side; the assistant never deletes a ref and never changes a GitHub setting.

### GitHub release files

GitHub Packages has no Python registry, so the package is not listed there; instead each tag's GitHub Release carries the registry's own wheel and source distribution (the same sha256, copied, never built again) and the change-log entry as its notes. `uv run python -m tools.release_files prepare` reads the registry anonymously, refuses a hash or version mismatch, a missing tag on `origin` or a missing change-log entry, and prints the upload command; it uploads nothing. The upload is that one command, approved first, with `--verify-tag`, so no tag is created on GitHub (the tag arrives by the mirror push). `uv run python -m tools.release_files verify` then compares GitHub's two files with the local copies through the public interface.

Never: `--clobber`, `gh release delete`, `gh release delete-asset`, an upload onto an existing release, a missing `--verify-tag`, or a GitHub Action. Recovery: a refused upload changes nothing on GitHub and is planned again; a wrong release or file is your decision on GitHub, and the assistant never deletes or replaces one.
