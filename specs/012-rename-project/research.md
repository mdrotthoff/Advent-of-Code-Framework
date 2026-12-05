# Research: Project Rename and GitHub Hosting

Decisions for the questions that the specification leaves to the design. *Observed* means checked in this repository; *owner check* means the owner confirms it after doing the step.

## R-01 The address tests (FR-001, FR-002, SC-001)

**Decision**: one new test file, `tests/repository/unit/test_project_addresses.py`, reads tracked files through the existing `tracked_text_files` and `repository_root` fixtures and checks three things:

1. **Site group**: the four `[project.urls]` entries of `pyproject.toml` (read with `tomllib`) and the README project-address sentence (the sentence that begins "The project lives at") name one address. Before the site moves it is the GitLab address; after it, the GitHub address (the test takes the address from the project file and requires the README sentence to equal it; it does not hard-code either address).
2. **Remote group**: the `Remote:` line of `CLAUDE.md` and the remote line of `.claude/gitlab-skill-rules.md` name one GitLab address. The two groups are never compared with each other.
3. **Old-address search**: no tracked current file contains the old project path. The excluded files are everything under `specs/` (design records of every feature, including this one, which may describe the old address) and `docs/user-acceptance-testing.md` (the history record), and the test file itself builds the old path from pieces so it never matches itself. The path comes from a constant in the test, not from the project file.

**Rationale**: it is the cheapest check that notices a stale address, and it follows the clarified rule (split by role, owner decision on 2026-12-05). *Observed*: the files that name the address today are `pyproject.toml` (4), `README.md` (2), `CLAUDE.md` (1), `.claude/gitlab-skill-rules.md` (1), `tools/history_audit.toml` (private terms only, no address) and history documents; `.gitlab-ci.yml` uses variables only.

**Alternatives**: one address everywhere (rejected by the owner: after the move the work still happens on GitLab); a network test that resolves the redirect (rejected: no network in tests, and the redirect is an owner check).

## R-02 The owner's steps and what follows each (FR-003, FR-004, FR-017)

**Decision**: the owner renames the GitLab project in the user interface (name `Advent-of-Code-Framework`, path `advent-of-code-framework`, same group); GitLab keeps the project number 79, so the registry address, the CI jobs and the install route do not change, and it redirects the old address for the web and for git (*owner check*: `git fetch` through the old address still works). Then, with one command that the owner approves, the assistant sets `origin` to the new address (`git remote set-url origin <new address>`). The owner renames the directory on disk; after that the assistant copies the Claude project memory folder and the plan folder from the old name to the new name (the folder name encodes the working directory), never deletes the old folder, and copies nothing that holds a credential. The steps are independent and can be done in either order; the repository changes (slice C1) come after the GitLab rename so the new address resolves.

**Rationale**: a redirect works from the old address to the new one only, so the files must not name the new address before it exists. `origin` can stay on the old address meanwhile.

## R-03 The mirror push (FR-007 to FR-011, SC-003, SC-004)

**Decision**: a documented procedure, not a script ([contracts/mirror-push.md](contracts/mirror-push.md)). The remote is called `github` and uses the owner's chosen address form (SSH or HTTPS; credentials only from the owner's own environment). Before a push: `git fetch origin --tags` (never with `--prune`), then the history audit exits 0 on `main` (`audited HEAD` recorded) and the commit to push equals the audited commit. The pushed refs are exactly those that exist on GitLab: for each branch name that `git ls-remote --heads origin` lists the refspec `refs/remotes/origin/<name>:refs/heads/<name>` (a stale remote-tracking ref of a branch deleted on GitLab is never pushed, because the project never prunes), and, for the tags that `git ls-remote --tags origin` lists, one refspec `refs/tags/<tag>:refs/tags/<tag>` each (a tag that exists only in the local clone is never pushed). The first push carries every such branch and tag; later pushes carry `main` and the new tags (tags that `origin` lists and `github` does not; another branch only when the owner asks). A refspec that begins with `+` or an empty source, and the options `--force`, `--force-with-lease`, `--mirror`, `--prune`, `--delete` and `--all` are never used; a non-fast-forward refusal is reported and the push is re-planned. The owner runs the first push in their own terminal or approves the exact command for the assistant to run.

**Rationale**: building the refspecs from `origin`'s remote-tracking refs means the mirror never carries a local-only branch (a branch that exists only on this machine), and the explicit refspecs cannot overwrite or delete anything. `--mirror` would also push the stash-like and remote-tracking refs and delete refs on GitHub; `--all` pushes local-only branches.

**Alternatives**: a GitLab push mirror (rejected by the owner: a GitHub token stored on GitLab); a script `tools/mirror_push.py` (rejected: a runnable tool invites other arguments; the procedure is rare and every run is approved anyway).

## R-04 Constitution 3.2.0 and the rules text (FR-015, FR-016)

**Decision**: a MINOR amendment (it materially expands what is allowed) that changes only the publishing bullet of the Additional Constraints and the version line, as 3.1.0 did. The bullet keeps the first sentences about building and publishing the distribution to the project's own GitLab package registry after the audit, and its last clause changes from "publishing to any other registry or remote requires its own amendment" to: a second git remote on GitHub MAY receive the code and the tags by an approved, hand-run, never forced push, only after the audit passes on the pushed commit, and publishing a distribution to any registry other than the project's own GitLab package registry requires its own amendment. `CLAUDE.md` replaces its rule "Nothing leaves the project's own GitLab" by the matching rule; the working agreements' release flow gains the mirror push step; `.claude/gitlab-skill-rules.md` keeps `origin` as the only target of the skills and adds that a push to `github` is its own approved action ([contracts/rules-text.md](contracts/rules-text.md)). Tests first: `tests/repository/unit/test_constitution.py` is changed to expect 3.2.0 and the new text.

**Rationale**: the owner's rule is that nothing leaves the local GitLab without an explicit decision; this is that decision, written down before the remote exists.

## R-05 The project site and release 0.5.0 (FR-012, FR-013, FR-014)

**Decision**: after the mirror holds the code, `pyproject.toml` `[project.urls]` is changed: Homepage and Repository name the GitHub repository, Changelog is the blob view of `CHANGELOG.md` on the default branch, Issues is the GitHub issues address ([contracts/project-site.md](contracts/project-site.md)); the README project-address sentence and Git install route follow; the registry install route stays on GitLab. `tests/repository/unit/test_package_metadata.py` already requires the URLs to agree and the private terms to appear only in the allowed fields; it changes to expect the GitHub forms. The release is made in the close-out merge request with `tools/release.py` (0.5.0; each feature is one MINOR release; the change-log body says what a package reader sees: the new project site addresses). The wheel and sdist of 0.5.0 are uploaded to the GitLab package registry by the manual job as before; versions 0.3.0 and 0.4.0 are never touched.

**Rationale**: only a new release can carry new metadata; the registry route is unchanged, so installing keeps working throughout.

## R-06 The audit data file and the audit gates (FR-005, FR-018)

**Decision**: the data file needs no new private term (the GitHub account name is the owner's user name, an existing term). The private-term entries for `pyproject.toml`, `README.md`, `CLAUDE.md`, `.claude/gitlab-skill-rules.md`, `docs/**` and `specs/**` already cover every file that this feature changes; the new test files read addresses from the project file at run time and hold no term as a literal. The staged audit (`--staged --message FILE`) runs before every commit of the feature, and the full audit runs on `main` before each mirror push. A new finding is shown to the owner and accepted only with approval, one at a time.

## R-07 Slicing and order (spec stories 1 to 4)

**Decision**: [plan.md](plan.md) table: C0 design, C1 rename (tests first), C2 constitution and rules (tests first), the mirror steps without a commit, C3 the project site and the close-out release, then the owner's publish and install check. The rename and the constitution slices come before the remote exists, so the repository never names a remote that the rules do not yet allow. Story 1 alone is shippable (the spec says so); story 2 needs C2 merged; story 3 needs the mirror to exist and to have passed the audit.

## R-09 The release files on GitHub (FR-021 to FR-025, SC-009, SC-010)

**Decision**: GitHub Packages offers no Python (PyPI) registry, so the package cannot appear in the repository's "Packages" list. Instead each tag gets a GitHub Release whose attachments are the registry's own wheel and source distribution, fetched by `tools/release_files.py` from the public simple index, checked by sha256 against the index and by version inside the wheel; the notes are the change-log entry. The upload is one approved `gh release create … --verify-tag` with the owner's logged-in `gh`; a check afterwards compares GitHub's assets with the local files through the public API.

**Rationale**: copying the published bytes (not building again) keeps one source of truth and lets the hashes prove it; `--verify-tag` means GitHub never gets a tag that did not come from GitLab through the audited mirror push; no token is stored anywhere because the owner's `gh` login is used by hand and the reads are anonymous. **Alternatives rejected**: a GitHub Actions build (a second build and a second place where something runs); a GitLab CI job with a GitHub token (a stored secret); public PyPI (a different, wider publication that would need its own decision).

## R-08 What stays unchanged (FR-001, FR-014, SC-006)

**Decision**: the history records (`specs/001` to `specs/007`, `docs/user-acceptance-testing.md`) keep the old address on purpose; published 0.3.0 and 0.4.0 keep their old metadata; `.gitlab-ci.yml`, the registry check and the publish jobs use variables and the project number, so they need no change; the GitLab package registry stays the only place a distribution is published, and its access level (public, set by the owner) is not touched by this feature.
