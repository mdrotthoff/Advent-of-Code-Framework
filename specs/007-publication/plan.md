# Implementation Plan: Publication Readiness

**Branch**: `007-000-publication` | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-publication/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`.

## Summary

Seven changes make the package fit to publish to this project's own GitLab package registry, and nothing leaves `gitlab.rotthoff.home`. A read-only history audit in `tools/` reports, for every commit of every ref the clone holds, token-like text, secret-bearing paths, puzzle material and private terms (commit, kind and path, never text), with accepted findings kept only in one reviewed data file. The wheel and the sdist carry authors, project addresses, keywords, a Python 3.15 classifier and the README as the long description. A manual, main-only CI job `publish` builds and uploads to the project's registry with the job's own credential, after a pre-flight check (a second small tool) that refuses a version that is already there. The constitution is amended to 3.1.0 to permit exactly that. The README, the working agreements and the task list say how to install, how to release and what is deferred. The close-out merge request makes release 0.4.0 with `tools/release.py`.

Technical approach (details in [research.md](research.md)): the amendment first, then the audit tool (tests first, with a scratch mutation run), then the audit of the real history and the owner's review of every accepted entry, then the metadata, then the registry check and the CI job with a test that reads the CI file, then the documents, then the release.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: none new; the two new tools use the standard library only (`subprocess`, `tomllib`, `urllib`, `argparse`) and reuse `tools/session_snapshot.py` (`scan_text`, the git environment helper, and a new streaming helper `stream_git` added there in slice C1, because `run_git` buffers all output) The shared token patterns of `tools/session_snapshot.py` are strengthened first (slice C1a).

**Storage**: one committed data file `tools/history_audit.toml` (private terms and accepted findings); nothing else is written by the tools; the audit and the check only read

**Testing**: pytest with the project marks; temporary git repositories with planted findings (built at run time) for the audit; a loopback `pytest-httpserver` for the registry check; a text parser of the CI file for the job test; the build tests of `tests/repository/integration` extended; scratch mutation drivers (not committed) for both tools and the CI test; no network, no real registry

**Target Platform**: Linux (owner's machine and the GitLab runner image `python:3.15-bookworm`)

**Project Type**: library (`aoc_framework`) inside a repository that also holds solutions, helpers and repository tools (`tools/`)

**Performance Goals**: the audit finishes on the current history (about 210 commits) in under one minute (SC-003); it streams the history and never holds it all in memory

**Constraints**: read-only tools; no token, password or user name other than GitLab's job credential in any file or log; owner-only handling of secrets unchanged; no network and no real registry in automated verification; coverage at least 90% (branch) over `src` and `tools`; Ruff `ALL`; Pyrefly clean; boundary guards of feature 005 and the keyword guard of feature 006 green; no change to cache layouts, account rules or site rules

**Scale/Scope**: 2 new tools (`tools/history_audit.py`, `tools/registry_check.py`), 1 new data file, 1 constitution bullet, 2 CI jobs (`publish` and the read-only `registry_probe`) and 1 stage, 5 `pyproject.toml` fields (readme, authors, keywords, urls, classifiers), 4 documents, about 5 new test areas (`tests/tools/history_audit`, `tests/tools/registry_check`, the CI-file test, the data-file test and the metadata tests in `tests/repository`)

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change). Checked against constitution v3.0.0; the amendment to 3.1.0 is slice A0.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass | The tools live in `tools/`, are not built into the distribution and are never imported by the framework (guard B1 already forbids `tools`); the wheel still holds only `aoc_framework`; the sdist gains the README (a decision recorded in research R-03). The Additional Constraints bullet about registries is the one thing amended (R-06). |
| II. Pinned Toolchain | Pass | No new dependency; the CI job uses the pinned `uv` of the existing jobs; Ruff and Pyrefly stay global; no YAML library is added (the CI test reads the file with a small parser, R-05). |
| III. Typed, Tested Code | Pass | Full annotations and Google docstrings in both tools; tests first. |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass | The audit exists to prove this for the whole history; reports never show matching text; the data file holds only terms the owner already publishes; no token anywhere; the job token is GitLab's own and is passed through the environment, never written. |
| V. Extend aocd, Don't Fork It | Pass | No change to the framework's code. |
| VI. Code Standards | Pass | Keyword calls in both tools (the call-site guard covers `tools/`); parameters positional-or-keyword; DRY: the scan patterns and the git environment are reused from `tools/session_snapshot.py`, which gains one streaming helper (`stream_git`) with its own tests rather than a copy of the environment code in the audit. |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | Branch `007-000-publication`; each commit and merge request approved separately; nothing deleted; the job runs only on `main` by hand and no remote other than the project's own is added. |
| VIII. Testing Standards | Pass | New tests mirror `tools/` (`tests/tools/history_audit`, `tests/tools/registry_check`); repository-level checks (metadata, CI file, data file, constitution text) go in `tests/repository`; no network (loopback server only); coverage over `src` and `tools` at least 90%. |
| IX. Plan First, Approve Separately | Pass | This plan was approved before any file was written; each later step is planned and approved before it starts. |

## Project Structure

### Documentation (this feature)

```text
specs/007-publication/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-10
├── data-model.md        # finding, audit data file, report, metadata fields, publish job, registry check, release
├── quickstart.md        # developer checks, the real audit, metadata inspection, CI lint, the owner's publish and install check
├── contracts/
│   ├── history-audit.md       # tools/history_audit.py: command, report, exit codes, read-only rule
│   ├── audit-data-file.md     # tools/history_audit.toml: shape, refusals, stale rule
│   ├── publish-job.md         # the CI job and tools/registry_check.py
│   └── package-metadata.md    # fields and archive contents
├── checklists/requirements.md
└── tasks.md             # from /speckit-tasks (not created here)
```

### Source Code (repository root)

```text
.specify/memory/constitution.md   # CHANGED (A0): one Additional Constraints bullet and the version line, 3.1.0
pyproject.toml                    # CHANGED: readme, authors, keywords, [project.urls], Python 3.15 classifier; version 0.4.0 at close-out
uv.lock                           # CHANGED: version at close-out
.gitlab-ci.yml                    # CHANGED: stage publish and the manual job; lint and test unchanged
CHANGELOG.md                      # CHANGED at close-out: 0.4.0
README.md, CLAUDE.md              # CHANGED: install routes, the two tools, release flow pointer
docs/working-agreements.md        # CHANGED: release flow end to end

tools/                            # plain folder of scripts, no __init__.py
├── history_audit.py              # NEW: the history audit
├── history_audit.toml            # NEW: private terms and accepted findings (reviewed entry by entry)
└── registry_check.py             # NEW: pre-flight check that a version is not yet in the registry

tests/
├── tools/history_audit/{unit,integration}/      # NEW
├── tools/registry_check/{unit,integration}/     # NEW (loopback server)
├── repository/unit/test_constitution.py         # NEW: the amended constitution text (version, bullet, five bullets, no Sync Impact Report)
├── repository/unit/ci_reader.py                 # NEW: the small CI-file reader (loaded by path from conftest)
├── repository/unit/test_audit_data_file.py      # NEW: the real data file is valid under the loader (never runs the audit)
├── repository/unit/test_ci_publish_job.py       # NEW: the CI file guard (manual, main-only, no literal credential, lint and test unchanged)
├── repository/unit/test_package_metadata.py     # NEW or extended: pyproject fields
├── repository/integration/test_build_contents.py  # CHANGED: README in the sdist, metadata in both archives
└── repository/unit/test_documents.py            # CHANGED: install routes, release flow, constitution 3.1.0, deferred GitHub
```

**Structure Decision**: no new package; both tools are repository tooling in `tools/` (constitution 3.0.0) mirrored by `tests/tools`; repository-level guards sit in `tests/repository`; the data file sits next to the tool it configures.

## Order of the implementation slices (grouped into merge requests by `/speckit-tasks`)

A0. Constitution 3.1.0 (owner command `/speckit-constitution`) and the committed spec, plan and tasks. B. The audit tool and its data-file loader, tests first, scratch mutation run. C. The audit of the real history: report to the owner, the data file reviewed entry by entry, the audit green. D. Package metadata and the README in the sdist, tests first. E. The registry check, the CI job and its guard, `/gl-ci lint`. F. Documents. G. Close-out: release 0.4.0 with the script, Status Implemented, tasks ticked. After G is merged the owner tags `v0.4.0`, starts the manual job and installs from the registry to check. Each slice is red-green, runs the whole suite, and is committed after approval. Within MR B the strengthened shared token patterns (C1a) come before the audit tool (C1); from C1 on every commit's gate runs the audit with `--staged --message FILE` so that the gate sees the commit it guards.

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A second tool, `tools/registry_check.py`, for the "never overwrite" rule | The group's "allow duplicates" package setting and the job-token scope cannot be read with the project token (403), so GitLab's own refusal of a repeated version cannot be relied on; a fail-closed check of the registry's package list makes FR-014 true by our own code and testable with a loopback server | Trusting GitLab's refusal leaves FR-014 unverifiable until the owner's first real upload; `uv publish --check-url` makes a duplicate succeed silently, which the spec forbids |
| Stronger shared token patterns in `tools/session_snapshot.py` (slice C1a), which changes feature 006's tool, its tests and `docs/session-handoff.md` | The audit reuses the snapshot's patterns (DRY) and the old set missed GitLab token families, GitHub tokens, PEM headers, URL credentials and hid any secret after a bare `sha256:`; one shared set strengthens both tools | Keeping the three old patterns leaves a known blind spot in a tool whose whole purpose is catching secrets; a second pattern set in the audit breaks DRY |
| `stream_git`, a streaming git helper added to `tools/session_snapshot.py` | `run_git` returns the whole output as bytes, so the audit could not stream `git log -p` (the spec and SC-003 require it) without copying the environment-stripping code | Copying the code into the audit breaks DRY; buffering the whole history in memory breaks the streaming requirement |
| A line-based reader of `.gitlab-ci.yml` inside one test | FR-016 needs the CI file read by a test and the project must not add a YAML dependency (Principle II) | PyYAML would be a new dev dependency needing an amendment for a single test |
| The Python licence classifier is not added | The licence is already stated by the SPDX expression `MIT` (`License-Expression`); a `License ::` classifier next to it is deprecated by PEP 639 (research R-03) | Adding both risks a refusal by a stricter index and says the same thing twice |
