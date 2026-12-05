# Implementation Plan: Project Rename and GitHub Hosting

**Branch**: `012-000-rename-project` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-rename-project/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`.

## Summary

Four changes give the project one name and a public home. (1) After the owner renames the GitLab project and the local directory, every current file that names the project uses the new name and address, and one small test file with three checks (the site group, the remote group and the old-address search) keeps them in step. (2) A constitution amendment (3.2.0), `CLAUDE.md`, the working agreements and the GitLab skill rules allow a second git remote called `github` for the code and the project site only. (3) A public GitHub repository is filled by a hand-run, approved push: the first push carries every branch and tag that GitLab has, later pushes carry `main` and the new tags, never forced and never deleting, and only after the history audit has exited 0 on the pushed commit. (4) The package metadata's project site moves to GitHub and release 0.5.0 carries it; the GitLab package registry stays the only place a distribution is published.

Technical approach (details in [research.md](research.md)): everything the tests need is read as text from tracked files (`tomllib` for the project file); the owner's steps (GitLab rename, directory rename, GitHub repository, credentials) happen first and are recorded from the owner's report; the repository changes go in tests-first slices, each gated by the staged history audit; the mirror push is a documented procedure with fixed refspecs rather than a script, so nothing can force or delete by accident.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: none new; the tests use the standard library, `pytest` and the existing helpers (`tools.history_audit`, `tools.session_snapshot`); no new tool script is added

**Storage**: tracked text files only (project file, README, `CLAUDE.md`, `.claude/gitlab-skill-rules.md`, `docs/working-agreements.md`, the constitution); the audit data file is edited only if the audit asks; nothing is written outside the repository except the copy of the Claude project memory and plan files (owner's machine, by the assistant, after the directory rename)

**Testing**: pytest with the project marks; text tests under `tests/repository/unit` (address agreement, old-address search, constitution and rule text, mirror-procedure text); the existing build and metadata tests are updated for the new URLs; no network, no real GitHub

**Target Platform**: Linux (owner's machine and the GitLab runner image)

**Project Type**: library (`aoc_framework`) inside a repository that also holds solutions, helpers and repository tools

**Performance Goals**: not applicable (no run-time change); the audit on the real history stays under one minute

**Constraints**: owner-only steps recorded only from the owner's report; no GitLab or GitHub setting changed by the assistant; no token, password or user name in any file, command or log; the history records stay as they are; the version changes only through `tools/release.py`; coverage stays at least 90% (expected 100%, no new code)

**Scale/Scope**: 5 current files change their address text (`pyproject.toml`, `README.md`, `CLAUDE.md`, `.claude/gitlab-skill-rules.md`, `docs/working-agreements.md`), 1 constitution bullet and version line, 3 new or extended test files, 1 release (0.5.0); the push procedure is documentation and owner-run commands

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change). Checked against constitution v3.1.0; the amendment to 3.2.0 is a planned slice, not a violation.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass | No source change; the wheel and sdist contents are unchanged except the metadata URLs. |
| II. Pinned Toolchain | Pass | No new dependency; no new tool. |
| III. Typed, Tested Code | Pass | New tests are typed and documented, written first. |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass | The audit must exit 0 on the pushed commit before every push; the procedure holds no credential; the owner supplies credentials from their own environment. |
| V. Extend aocd, Don't Fork It | Pass | No change. |
| VI. Code Standards | Pass | Only test code and text files change; keyword calls, docstrings and DRY as before (the address reading helper is shared by the two tests). |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | Branch `012-000-rename-project`; each commit and merge request approved separately; nothing is deleted; `main` stays protected; the mirror push never deletes a branch or tag. |
| VIII. Testing Standards | Pass | Tests mirror their subject (`tests/repository`); no network; coverage kept. |
| IX. Plan First, Approve Separately | Pass | This plan was approved before any file was written; each later step is planned and approved first. |
| Additional Constraints (publishing) | Amended in this feature | 3.1.0 says publishing to any other registry or remote needs its own amendment; adding the `github` remote therefore needs 3.2.0 (research R-04), made first in its own slice and merge request. |

## Project Structure

### Documentation (this feature)

```text
specs/012-rename-project/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-08
├── data-model.md        # address groups, mirror state, audited commit, project site
├── quickstart.md        # the order of the owner's steps and the validation scenarios
├── contracts/
│   ├── address-agreement.md
│   ├── mirror-push.md
│   ├── rules-text.md
│   └── project-site.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pyproject.toml                                   # project URLs: GitLab new address, then GitHub
README.md                                        # address sentence, remote update, Git route
CLAUDE.md                                        # Remote line, the publishing and remote rules
.claude/gitlab-skill-rules.md                    # the project address; origin only; push to github separately approved
docs/working-agreements.md                       # release flow: audit, mirror push, tag, recovery
.specify/memory/constitution.md                  # 3.2.0 (one bullet and the version line)
tests/repository/unit/
├── test_project_addresses.py                    # new: the two groups, the old-address search
├── test_constitution.py                         # updated: 3.2.0 text
├── test_documents.py                            # updated: rules, flow and mirror text
└── test_package_metadata.py                     # updated: the site URLs after the move
```

**Structure Decision**: no new module or script. The address reader is a small helper inside the new test file (the existing `repository_root` and `tracked_text_files` fixtures supply the files); the mirror push is documented as a procedure with fixed refspecs and run by the assistant only after the owner approves the exact text, because a script that could be run with other arguments would be the way a forced or deleting push happens.

## Slices and merge requests

| Slice | Content | MR |
|-------|---------|----|
| C0 | This design (documents only) | A0 |
| C1 | The rename: tests first (the two address groups, the old-address search), then the new address in the project file, README, `CLAUDE.md` and the skill rules; the audit data file checked | A |
| C2 | Constitution 3.2.0 and the rules text (`CLAUDE.md`, working agreements, skill rules), tests first | B |
| C2m | Owner and assistant steps, no commit: audit on `main`, `github` remote, first push of every branch and tag | (after B) |
| C3a | The project site on GitHub (project file, README, tests) | C |
| C3b | The close-out: release 0.5.0 with `tools/release.py` and the records | C |
| T-end | After MR C: audit on `main`, mirror push of `main` and the new tags, tag `v0.5.0`, manual publish and install check (owner, recorded from the report) | (none) |
| D0 | Enhancement (User Story 5): spec, contract `github-release.md`, research R-09, tasks Phase 8 (documents only) | D |
| D1 | `tools/release_files.py` with its tests (first), constitution 3.3.0, `CLAUDE.md`, working agreements, skill rules, README third install route, with their tests | D |
| D-end | After MR D: mirror push of `main`; back-fill of 0.5.0 and 0.4.0 (prepare, approved upload, verify) | (none) |

## Complexity Tracking

No constitution violations to justify.
