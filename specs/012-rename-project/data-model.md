# Data Model: Project Rename and GitHub Hosting

## Address groups

| Group | Members | Rule |
|-------|---------|------|
| Site | the four `[project.urls]` entries of `pyproject.toml` (Homepage, Repository, Changelog, Issues) and the README project-address sentence | They name one project address. Before the site moves: the GitLab address (new name). After: the GitHub repository (Homepage, Repository, Changelog blob view, Issues). Changelog and Issues are derived from the repository address by fixed suffixes. |
| Remote | the `Remote:` line of `CLAUDE.md`, the remote line of `.claude/gitlab-skill-rules.md`, the `origin` remote | They name the GitLab address (new name), always, because GitLab is the only place where changes are made. |

The groups are compared inside, never with each other. The old address (the old project path under the same host) appears in no tracked current file; the excluded files are everything under `specs/` and the user acceptance record.

## Mirror state

| State | Meaning | Allowed next step |
|-------|---------|-------------------|
| none | no `github` remote | the owner creates the public repository; the `github` remote is added by an approved command |
| connected, empty | the remote exists, nothing pushed | the first push (every branch and tag that GitLab has) after the audit |
| mirrored | GitHub holds the pushed commits | after each merge: audit, then a push of `main` and the new tags |

State is read from `git remote -v` and `git ls-remote github`; it is not stored in any file.

## Audited commit

A short commit id printed by the audit (`audited HEAD <id>`) when it exits 0 on `main`. A mirror push may carry `main` only when its tip equals the audited commit; the id is recorded in the working agreements' flow step and in the owner's report.

## Project site (per release)

| Release | Site addresses |
|---------|----------------|
| 0.3.0, 0.4.0 | the old GitLab address (published, never changed) |
| 0.5.0 | the GitHub repository (home page, repository, change log), GitHub issues |

## Rule texts

The publishing bullet of the constitution (3.1.0 to 3.2.0), the `Rules` and `Tooling` entries of `CLAUDE.md`, section 7 of the working agreements (the release and mirror flow) and the numbered rules of the GitLab skill rules. Their exact wording is in [contracts/rules-text.md](contracts/rules-text.md).
