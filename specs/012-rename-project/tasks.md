---

description: "Task list for feature 012 - project rename and GitHub hosting"
---

# Tasks: Project Rename and GitHub Hosting

**Input**: Design documents from `/specs/012-rename-project/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (address-agreement.md, mirror-push.md, rules-text.md, project-site.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every change to a file that a test can read is preceded by its test task, and the test is run and seen to fail (red) before the file changes (green).

**Organization**: owner steps first (the renames cannot be done by the assistant), then user-story phases ordered by dependency, not priority: US1 (one name everywhere), US4 (the rules and constitution 3.2.0, before the remote exists), US2 (the mirror), US3 (the project site and the release). Each phase ends with a commit slice and a merge-request checkpoint, as in feature 007.

## Format: `[ID] [P?] [Story] Description {Cn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US4 (user-story phases only)
- **{Cn}**: the commit that contains the task (see "Commit slices"); a task without a tag changes no tracked file (an owner step or a check)

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail, then change the files. A commit contains one slice's tests **and** the files together, because pre-commit runs pytest. Ticks in this file ride in the next commit.
- **Test layout**: repository-level text checks go in `tests/repository/unit` (the existing `repository_root` and `tracked_text_files` fixtures); no new tool script and no new dependency.
- **No network, no real GitLab or GitHub**: tests read tracked files only; the redirect, the remote and the push are owner or approved-command checks recorded from the owner's report.
- **Token shapes and addresses in documents**: design documents describe token shapes in prose, never as a literal the shared patterns would flag; tests build the old project path from pieces and read the new addresses from the project file, so no private term is a literal in a test.
- **Guard-only runs**: the coverage gate fails any partial run on its own, so every run of only some tests passes `--no-cov` (for example `uv run pytest --no-cov -n 0 -p no:randomly tests/repository/unit/test_project_addresses.py`).
- **The audit gate**: before every commit the gate runs `uv run python -m tools.history_audit --staged --message FILE` (FILE holds the proposed commit message, written to the scratchpad): status 0, no finding for `STAGED`, no stale entry. A new finding is shown to the owner and accepted only with approval, in the same commit; a token pattern in a message is a hard stop.
- **Owner-only steps** (the GitLab rename, the directory rename, the GitHub repository, credentials, the first push result, the publish job) are recorded only from the owner's report; the assistant changes no GitLab or GitHub setting.
- **Mutation run**: each slice that adds a check runs a scratch mutation driver (not committed) and the commit message records the numbers.
- **Single authority**: names, texts and commands are defined in `data-model.md` and the four contracts; this file points at them.
- Every commit message and merge request is presented for approval before it runs (Principle IX). Branches only through `/gl-branch`; none is deleted. The version changes only through `tools/release.py`.

## Commit slices

| Tag | Commit |
|-----|--------|
| C0 | the spec, the clarification, the design and this task list (`docs:` commits on `012-000-rename-project`; MR A0) |
| C1 | `feat: use the new project name and address` (US1; MR A; the address tests, then the project file, README, `CLAUDE.md` and the skill rules) |
| C2 | `docs: allow a GitHub remote for code and the project site` (US4; MR B; constitution 3.2.0, `CLAUDE.md`, working agreements, skill rules, with their tests) |
| C3a | `feat: point the project site to GitHub` (US3; MR C; the project file, README and metadata tests) |
| C3b | `release: 0.5.0, project rename and GitHub hosting` (US3; MR C; `tools/release.py`, spec Status, tasks ticked) |
| D0 | `docs: add GitHub release files to feature 012` (US5; MR D; spec, contract, research, plan, this task list) |
| D1 | `feat: attach the published files to a GitHub Release` (US5; MR D; the tool and its tests, constitution 3.3.0, documents and their tests) |

## Merge requests

| MR | Branch | Contents |
|----|--------|----------|
| A0 | `012-000-rename-project` | spec, clarification, design, this task list |
| A | `012-001-rename-addresses` | **C1** |
| B | `012-002-github-rules` | **C2** |
| C | `012-003-project-site` | **C3a**, **C3b** |
| D | `012-004-release-files` | **D0**, **D1** |

## Phase 1: Setup (C0)

- [x] T001 Spec, clarification and design committed on `012-000-rename-project` (`469fbd1`, `e127d76`, `b292220`). {C0}

## Phase 2: Owner steps before any repository change (no commit)

**Purpose**: the new address must exist before a file names it (a redirect works from the old address to the new one only).

- [x] T002 The owner renames the GitLab project in the user interface (name `Advent-of-Code-Framework`, path `advent-of-code-framework`, same group), checks that the old address still redirects and reports the new address. Recorded from the owner's report. (FR-017)
- [x] T003 With one command the owner approves (`git remote set-url origin <new address>`) the assistant sets `origin`; `git fetch origin` (never with `--prune`) works afterwards. (FR-003)
- [x] T004 The owner closes the Claude session and the VS Code window, renames the local directory to `Advent-of-Code-Framework`, reopens VS Code on the new folder and starts a new session in it; the assistant copies the Claude project memory folder and the plan folder (and the session files, so `claude --resume` lists the old sessions) from the old folder name to the new one, keeps the old folder, copies no credential and lists what was copied. Then the assistant repairs the virtual environment, with the owner's approval of the exact command: the console scripts in `.venv/bin` and the editable-install file `advent_of_code_framework.pth` hold the old absolute path, so `uv sync --reinstall` (or `uv venv --clear` then `uv sync`) is run in the new folder and `uv run pytest` confirms it (the pre-commit hook needs no change: it names no repository path); the owner also updates any environment variable outside the repository that holds the old path (`AOC_FRAMEWORK_DATA_DIR` is unset here). (FR-004, FR-017)

**Checkpoint**: `origin` and the working directory have the new name; nothing in the repository has changed yet.

---

## Phase 3: User Story 1 - The project has one name everywhere (Priority: P1) {C1}

**Goal**: every current file names the project by its new name and address; two small tests keep the groups in step; the history records stay as they are (FR-001, FR-002, FR-005, SC-001, SC-002).

**Independent Test**: the address test passes on the changed files and fails for each planted change; a search of the tracked current files for the old project path finds nothing; the audit exits 0.

- [x] T005 [US1] Write `tests/repository/unit/test_project_addresses.py` per `contracts/address-agreement.md`: the site group (the four `[project.urls]` entries read with `tomllib` and the README project-address sentence and Git route agree), the remote group (the `Remote:` line of `CLAUDE.md` and the remote line of `.claude/gitlab-skill-rules.md` agree on the GitLab address), the old-address search over the tracked current files (excluded: everything under `specs/` and `docs/user-acceptance-testing.md`; the old path is built from pieces), the README remote-update command with the new address only, and the self-tests (two positive and three negative made-up fixtures per check). Run it and record why it fails (the files still name the old address). {C1}
- [x] T006 [US1] Change `pyproject.toml` `[project.urls]` (Homepage, Repository, Changelog, Issues) to the new GitLab address, and `README.md`: the project-address sentence, the Git install route, and one sentence with the remote update command for an existing clone (new address only; the old address is not written). {C1}
- [x] T007 [P] [US1] Change the `Remote:` line of `CLAUDE.md` and rule 1 of `.claude/gitlab-skill-rules.md` to the new GitLab address (project number 79 unchanged). {C1}
- [x] T008 [US1] Check the audit data file: `uv run python -m tools.history_audit` exits 0 with no stale entry and `tests/repository/unit/test_audit_data_file.py` passes; change `tools/history_audit.toml` only if the audit asks, with the owner's approval of each entry. (FR-005) {C1}
- [x] T009 [US1] Scratch mutation run over the address checks in a copy (one `[project.urls]` entry changed, the README sentence changed, the `Remote:` line changed, the skill-rules line changed, the old address added back to a current file, the README update command removed); each must fail `test_project_addresses.py`; a miss gets a test; the numbers go into the commit message. {C1}
- [x] T010 [US1] Whole-tree gates (`uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check`, `uv run pytest`, `uv lock --check`), the token scans, the audit gate; present the C1 commit message for approval and commit. **MR A checkpoint**: `/gl-branch --feature 12 rename-addresses` before T005; push, check the pipeline, the owner runs `/gl-mr` and merges; then `/gl-sync`. After MR A merges, the owner or the assistant clones from the new address into a temporary folder outside the repository, runs `uv sync --locked` and `uv run pytest` there and records the result (SC-002); the unchanged tests of the cache, account and site modules passing is the evidence for FR-020. {C1}

**Checkpoint**: the rename is complete and shippable without the mirror.

---

## Phase 4: User Story 4 - The rules match what is now allowed (Priority: P4, done before the mirror) {C2}

**Goal**: the constitution allows a `github` remote for code and tags only, and the working instructions and skill rules say the same, before the remote exists (FR-015, FR-016, SC-007).

**Independent Test**: the constitution reads 3.2.0 and differs from 3.1.0 only in the publishing bullet and the version line; the text tests over `CLAUDE.md`, the working agreements and the skill rules pass.

- [x] T011 [P] [US4] Change `tests/repository/unit/test_constitution.py` to expect version 3.2.0 and the statements of `contracts/rules-text.md` (a `github` remote for code and tags by an approved, hand-run, never forced push after a passing audit; distributions only to the project's own GitLab package registry; anything else needs its own amendment; only the publishing bullet and the version line differ from 3.1.0), and extend `tests/repository/unit/test_documents.py` for the `CLAUDE.md` rule, the working-agreements flow with the mirror step (preconditions, the never-list, the check after a push, the recovery) and the skill rules (`origin` is the only target of the skills; a push to `github` is its own approved action). Run them and record why they fail. {C2}
- [x] T012 [US4] Amend `.specify/memory/constitution.md` to 3.2.0 (the one Additional Constraints bullet and the version line, Last Amended today); no Sync Impact Report comment is left in the file. {C2}
- [x] T013 [US4] Edit `CLAUDE.md` (replace the rule "Nothing leaves the project's own GitLab" and the Tooling "Publishing" entry), `docs/working-agreements.md` section 7 (the flow gains the audit before the first push, the mirror push of `main` and the new tags with the refspecs and the never-list of `contracts/mirror-push.md`, the check afterwards, the recovery; TODO-011 and TODO-012 recorded as done by feature 012) and `.claude/gitlab-skill-rules.md` (the new rule). {C2}
- [x] T014 [US4] Scratch mutation run over the rule checks (the bullet dropped, the version left at 3.1.0, a never-list item removed, the skill-rules rule removed, `CLAUDE.md` rule restored to the old wording); each must fail; the numbers go into the commit message. {C2}
- [x] T015 [US4] Whole-tree gates, the token scans, the audit gate; present the C2 commit message for approval and commit. **MR B checkpoint**: `/gl-branch --feature 12 github-rules` before T011; push, check the pipeline, the owner runs `/gl-mr` and merges; then `/gl-sync`. {C2}

**Checkpoint**: the rules allow the remote; no remote exists yet.

---

## Phase 5: User Story 2 - A public GitHub mirror holds the code (Priority: P2) (owner and approved commands, no commit)

**Goal**: the public repository exists, the `github` remote is connected and holds every branch and tag that GitLab has, after the audit passed on the pushed commit (FR-006 to FR-011, SC-003 to SC-005).

**Independent Test**: after the first push, `git ls-remote github refs/heads/main` equals `git rev-parse origin/main` and the tags match; no force or deletion was used; no token appears anywhere.

- [x] T016 [US2] The owner creates the public GitHub repository `mdrotthoff/Advent-of-Code-Framework` (empty: no README or licence file added there), sets the credentials in their own environment and reports the address form (SSH or HTTPS). Recorded from the owner's report. (FR-006, FR-010, FR-017)
- [x] T017 [US2] On `main` after the merge of MR B: `git fetch origin --tags` (never with `--prune`), `/gl-sync`, then the owner or the assistant runs `uv run python -m tools.history_audit`: exit 0; record the `audited HEAD` line; it must equal `git rev-parse --short=12 main`. A finding stops the mirror and is re-planned. (FR-009)
- [x] T018 [US2] Add the remote with one approved command (`git remote add github <address>`); `origin` is unchanged. (FR-007)
- [x] T019 [US2] The first mirror push: the exact commands of `contracts/mirror-push.md` (one refspec per branch name that `git ls-remote --heads origin` lists and one per tag that `git ls-remote --tags origin` lists) are shown with the list of branch names and approved first; nothing forced, deleted, mirrored or pruned. (FR-008)
- [x] T020 [US2] Check the result and record it from the owner's report: `git ls-remote github refs/heads/main` equals `origin/main`; the tags match; no credential in any command or output. (SC-004, SC-005)
- [x] T021 [US2] The task list (outside git, `local/to-do.md`): TODO-011 and TODO-012 marked done by feature 012; the tracked record is the working agreements of T013. (FR-019)

**Checkpoint**: GitHub holds the code; the package metadata still names GitLab.

---

## Phase 6: User Story 3 - The project site is GitHub (Priority: P3) {C3a} {C3b}

**Goal**: the package metadata's project site names GitHub and release 0.5.0 carries it; the registry route and the published 0.3.0 and 0.4.0 are unchanged (FR-012, FR-013, FR-014, SC-006).

**Independent Test**: a build shows the GitHub addresses and version 0.5.0 in the metadata of both archives; the tests that read the project file and the README pass; installing from the GitLab registry still works.

- [x] T022 [P] [US3] Change `tests/repository/unit/test_package_metadata.py` and the metadata test of `tests/repository/integration/test_build_contents.py` to expect the GitHub forms of `contracts/project-site.md` (read from the project file: Homepage and Repository equal, Changelog the blob view of `CHANGELOG.md`, Issues the repository's issues address), and extend `tests/repository/unit/test_project_addresses.py` so the site group is checked on the GitHub address while the remote group stays on GitLab; also change `tests/repository/unit/test_documents.py`: the README Git route no longer asserts "needs read access to the repository", it asserts that the route names the public GitHub repository and needs no credentials. Run them and record why they fail. {C3a}
- [x] T023 [US3] Change `pyproject.toml` `[project.urls]` and the README project-address sentence and Git install route to the GitHub repository (the registry install route stays on GitLab); the Git route sentence says it installs a tagged version from the public GitHub repository and needs no credentials, and the registry route keeps its own sentence about the GitLab registry being public. {C3a}
- [x] T024 [US3] Audit gate over the staged change: the account name appears only in the project file and the README body, which the data file accepts; a new finding is shown to the owner and accepted only with approval, in this commit. Whole-tree gates; present the C3a commit message for approval and commit. {C3a}
- [x] T025 [US3] Close-out: show the owner the release summary file (what a package reader sees: the project site now points to GitHub; the install route and the package are unchanged); after approval, with the tree clean, run `uv run python -m tools.release --summary FILE` as a dry run and then with `--apply` (0.5.0 in `_about.py`, `pyproject.toml`, `uv.lock`, `CHANGELOG.md`; guards V1 and V2 pass); set `specs/012-rename-project/spec.md` Status to Implemented; tick the tasks not yet ticked among T001 to T026 (T027 and T028 stay open until they happen); update `local/to-do.md` and the memory notes. {C3b}
- [x] T026 [US3] Whole-tree gates, the token scans, the audit gate; present the C3b commit message for approval and commit. **MR C checkpoint**: `/gl-branch --feature 12 project-site` before T022; push, check the pipeline, the owner runs `/gl-mr` and merges; then `/gl-sync`. {C3b}

**Checkpoint**: version 0.5.0 is ready to publish with the GitHub project site.

---

## Phase 7: Final owner steps (recorded only from the owner's report)

- [x] T027 After the merge of MR C: the owner runs `uv run python -m tools.history_audit` on `main` (exit 0; record `audited HEAD`); the owner creates the lightweight tag `v0.5.0` on that commit (no message) and pushes it to `origin`; the audit is run again (exit 0; the tag adds no content); then the assistant, with approved text, pushes `main` and the new tags to `github` per `contracts/mirror-push.md`. (FR-008, FR-009)
- [x] T028 The owner starts the manual `publish` job in the `main` pipeline, installs 0.5.0 from the GitLab package registry in a fresh environment and imports `aoc_framework`, and starts the job again: it must fail at the registry check with the published files unchanged; report whether the metadata shows the GitHub addresses. (FR-013, FR-014)
- [ ] T029 Plan feature 008 (the solution framework and runner) only when the owner asks.

**Checkpoint**: feature 012 is released and installable; GitHub is the project site and a mirror.

---

## Phase 8: User Story 5 - The published files are on a GitHub Release (Priority: P5) {D0} {D1}

**Goal**: each tagged version has a GitHub Release with the registry's own wheel and source distribution (same sha256) and its change-log entry; the rules allow it (constitution 3.3.0); no version bump (FR-021 to FR-025, SC-009, SC-010).

**Independent Test**: `prepare` for 0.5.0 writes two files whose hashes match the registry and the notes; after the approved upload `verify` exits 0; a fresh environment installs the wheel from the release address.

- [x] T030 [US5] Spec (User Story 5, FR-021 to FR-025, SC-009, SC-010, terms, edge cases, clarification), `contracts/github-release.md`, research R-09, plan slices and this phase; T027 and T028 ticked from the owner's report. {D0}
- [x] T031 [US5] Write `tests/tools/release_files/unit` and `integration` per `contracts/github-release.md`: a loopback simple index and a fake GitHub API (pytest-httpserver), made-up wheel and sdist bytes; cases: success, a hash mismatch, no or two wheels, the wrong version in the metadata, a missing tag, no change-log entry, the printed command (`--verify-tag`, no `--clobber`, no token), and `verify` with a matching release, a changed hash, a missing and a third asset. Run them and record why they fail. {D1}
- [x] T032 [US5] Write `tools/release_files.py` (`prepare`, `verify`; standard library only; read-only towards the registry and GitHub; exit 0/1/2). {D1}
- [x] T033 [P] [US5] Change `tests/repository/unit/test_constitution.py` to 3.3.0 with the release-files sentence, and extend `tests/repository/unit/test_documents.py` for `CLAUDE.md` (rule, Publishing, the tool in the layout), the working agreements (the flow step and the "GitHub release files" subsection with the never-list), skill rule 9 and the README third install route. Run them and record why they fail. {D1}
- [x] T034 [US5] Amend the constitution to 3.3.0 (the publishing bullet and the version line only); edit `CLAUDE.md`, `docs/working-agreements.md` section 7, `.claude/gitlab-skill-rules.md` rule 9 and the README "Installing" section. {D1}
- [x] T035 [US5] Scratch mutation run over the tool checks and the text checks; each must fail; the numbers go into the commit message. {D1}
- [x] T036 [US5] Whole-tree gates, the token scans, the staged audit; present the D1 commit message for approval and commit. **MR D checkpoint**: push, check the pipeline, the owner runs `/gl-mr` and merges; then `/gl-sync`. {D1} Done: `1596bb2`; MR D !46 merged as `e2d04dc` (pipeline 172 green).
- [x] T037 [US5] After the merge: the audit on `main` (exit 0, `audited HEAD` = `main`), then the approved mirror push of `main` to `github`. Recorded. Done: the owner's audit exited 0 on `e2d04dc84680` (247 commits); the approved push moved GitHub `main` from `9c81c5f` to `e2d04dc` (and added the branch `012-004-release-files`); branches and tags equal GitLab's.
- [x] T038 [US5] Back-fill 0.5.0, then 0.4.0: `prepare` (the assistant), the approved `gh release create … --verify-tag` (the assistant with the owner's `gh`, or the owner), `verify` (exit 0), and a fresh install from the release address with `import aoc_framework`. Recorded from the results and the owner's report. (SC-009) Done: Releases v0.5.0 and v0.4.0 (the older one with the approved `--latest=false`) were created with `--verify-tag`; `verify` exited 0 for both; fresh environments installed each wheel from its release address and imported the matching version.
- [x] T039 Tick T031 to T038 and set the spec Status to Implemented in the next commit that touches this feature's documents. Done by the close-out commit on `012-006-close-out`.

**Checkpoint**: GitHub shows each released version with its files; the registry stays the source of the bytes.

**After the feature** (not a task of this feature, recorded for the history): the branch `012-005-update-packages` (MR !47, merged as `3af45c8`) moved the toolchain to uv 0.13.13, Ruff 0.17.6 and Pyrefly 1.5.2 and every locked package to its latest version (aocd 2.2.1 after re-checking the design research), added a guard that keeps the uv of CI inside the build-backend range, and released 0.5.1 (patch). The release followed the flow end to end: the owner's audit exited 0 on `3af45c88d86f` (250 commits) before and after the tag; the lightweight tag `v0.5.1` is on `origin` and `github`; the `publish` job ran, the owner's install check printed `0.5.1` and a second run failed at the registry check; GitHub Release v0.5.1 (Latest) holds the registry files (`verify` exit 0).

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 (new name and address in current files; history unchanged) | T005 to T007, T010 |
| FR-002 (the two address groups tested) | T005, T009, T022 |
| FR-003 (`origin` changed by an approved command) | T003 |
| FR-004 (memory and plan files follow the directory) | T004 |
| FR-005 (audit data file valid, audit exits 0) | T008, T010, T017, T024 |
| FR-006 (the owner creates the public repository) | T016 |
| FR-007 (`github` remote, `origin` unchanged and the only skill target) | T011, T013, T018 |
| FR-008 (mirror push: approved, never forced or deleting, first push every branch and tag) | T011, T013, T019, T027 |
| FR-009 (audit exits 0 on the pushed commit first) | T017, T027 |
| FR-010 (no token anywhere) | T010, T016, T020, T026 |
| FR-011 (GitLab is the only place where changes are made) | T011 to T013, T019 |
| FR-012 (project site on GitHub, tested) | T022, T023 |
| FR-013 (release 0.5.0 with the release script) | T025, T028 |
| FR-014 (GitLab registry the only place a distribution is published) | T011, T022, T028 |
| FR-015 (constitution 3.2.0) | T011, T012, T014 |
| FR-016 (CLAUDE.md, working agreements, skill rules, with tests) | T011, T013, T014 |
| FR-017 (owner-only steps recorded from the report) | T002, T004, T016, T020, T027, T028 |
| FR-018 (staged audit before each commit; version only through the release script) | T010, T015, T024 to T026 |
| FR-019 (TODO-011 and TODO-012 recorded as done) | T013, T021 |
| FR-020 (no change to cache layouts, account rules or site rules) | T010, T015, T026 (the gates and the unchanged tests) |
| SC-001 | T005, T006, T009 |
| SC-002 | T010, T017 |
| SC-003 | T017, T019, T027 |
| SC-004 | T020 |
| SC-005 | T010, T016, T020, T026 |
| SC-006 | T025, T028 |
| SC-007 | T011 to T015 |
| SC-008 | T002, T004, T016, T020, T027, T028 |
| FR-021 (constitution 3.3.0) | T033, T034, T035 |
| FR-022 (the tool: registry files, hashes, notes, command) | T031, T032, T035 |
| FR-023 (approved upload, `--verify-tag`, nothing replaced or deleted) | T031, T034, T038 |
| FR-024 (check after the upload) | T031, T032, T038 |
| FR-025 (back-fill 0.5.0 and 0.4.0, no bump) | T038 |
| SC-009 | T038 |
| SC-010 | T031, T036, T038 |

## Dependencies and order

- Phase 2 (owner steps T002 to T004) precedes every repository change; T002 precedes T006 and T007 (the new address must exist).
- Phase 3 (C1) is independent of the constitution slice; Phase 4 (C2) needs only the branch from `main` after MR A is merged (their files differ except `CLAUDE.md` and `.claude/gitlab-skill-rules.md`, which both change, so MR B follows MR A).
- Phase 5 needs MR B merged (the rules allow the remote) and a clean audit on `main` (T017) before T018 and T019.
- Phase 6 needs Phase 5 complete (T020 reported) so the project site names a repository that exists.
- Phase 7 needs MR C merged.
- Phase 8 needs Phase 7 (the published 0.5.0 and its tag on both remotes); T037 and T038 need MR D merged.

## Parallel opportunities

- Within C1: T005 first, then T006 and T007 in parallel (different files); within C2: T011 (tests) first, then T012 and T013 in parallel.
- T022 (tests) can be written while the owner creates the repository (T016); the commit waits for T020.

## Implementation strategy

- **MVP**: Phases 2 and 3 (the rename) are shippable alone and give one name everywhere.
- **Incremental delivery**: MR A (rename), then MR B (rules), then the owner and approved-command mirror steps, then MR C (site and release 0.5.0); each merge request is small, tests first, mutation-checked and gated by the staged audit.
- Every step that publishes or pushes outside GitLab is its own approved action; nothing is ever forced or deleted.
