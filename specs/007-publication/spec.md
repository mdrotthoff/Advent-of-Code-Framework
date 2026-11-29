# Feature Specification: Publication Readiness

**Feature Branch**: `007-000-publication`

**Created**: 2026-11-28

**Status**: Draft

**Input**: User description: "Feature 007: publication readiness (package `aoc_framework`, features 001 to 006 unchanged for callers). A read-only, tested history audit script in `tools/` that scans every commit of every branch for token-like text, tracked secret-bearing paths, puzzle solutions, text and inputs, and private data, and reports commit, path and kind, never the text; findings are accepted only through one reviewed allow-list file; exit 0 clean, 1 findings. The package metadata of a publishable distribution, checked in the built wheel and sdist by tests. A manual, main-only CI job `publish` that uploads the built wheel and sdist to the project's own GitLab package registry with the job token; an already published version is never overwritten. A constitution amendment (MINOR, 3.1.0). Documents: README install section, the release flow, TODO-011/012 recorded as deferred. The release 0.4.0 made with `tools/release.py` in the close-out merge request. Out of scope: GitHub or any remote outside GitLab, PyPI or TestPyPI, a history rewrite, the solution runner (008), progress tracking (009)."

## Terms

- **History audit**: a read-only check, started by the owner, of everything the repository's history contains: every commit reachable from any ref the repository holds (local branches, remote-tracking branches and tags), both the paths it touches and the lines it adds.
- **Finding**: one thing the audit reports, named by the short commit id, the path and the kind of match. A finding never shows the matching text.
- **Kind**: the class of a finding: *token-like text* (the three patterns of the shutdown snapshot: a session cookie, a GitLab token, a long hexadecimal string that is not a lock-file hash), *secret-bearing path* (`aoc-data/`, `local/`, `.env` files other than the template, `accounts.json`, `tokens.json`, `users.json`), *puzzle material* (a path that is a puzzle solution, input or saved page: `src/aoc/y*/day_*.py`, `input*.txt`, `*.input`, and `*.html` outside `docs/`, `tests/` and `specs/`) and *private term* (one of the owner's private terms: the email address `drotthoff@gmail.com`, the host name `gitlab.rotthoff.home` and its short form `rotthoff.home`, the full name David Rotthoff and the user name `mdrotthoff`).
- **Audit data file**: the one reviewed, committed file that holds the private-term list and the accepted findings (the allow-list). Nothing is accepted anywhere else. An accepted finding names a kind, a path pattern and a reason, and applies to every commit.
- **Accepted finding**: a finding the owner has reviewed and allowed, with a written reason, in the audit data file.
- **Package registry**: the Python package index that the project's own GitLab project provides (`gitlab.rotthoff.home`). It is the only registry this feature publishes to.
- **Publish job**: the manual continuous-integration job that uploads the built wheel and sdist to the package registry.
- **Release**: a new version of the package, made with `tools/release.py`: the version bump, the change-log entry and the lock file together.

## Clarifications

### Session 2026-11-28

- Q: Which terms does the audit treat as private data? → A: The email address, the private host name (with its short form), the full name and the user name. Because the name and user name are authorship and appear throughout the history, their occurrences are expected to be accepted by path pattern, each with a reason.
- Q: How does the audit recognise puzzle material? → A: By path only, with a precise set: `src/aoc/y*/day_*.py` (solutions), `input*.txt` and `*.input` (inputs), and `*.html` outside `docs/`, `tests/` and `specs/` (saved pages); no content guessing.
- Q: How narrowly is an accepted finding scoped? → A: By kind, path pattern and a written reason, applying to every commit; there is no commit limit.
- Q: Which refs does "every branch" cover? → A: Every ref the repository holds (local branches, remote-tracking branches and tags); the audit never fetches.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Know that no secret or private data is in the history (Priority: P1)

Before the package is published anywhere, the owner can run one command and learn whether any commit, on any branch, ever contained a token, a secret file, puzzle material or private data. The report names the commit, the path and the kind, never the text, so reading it leaks nothing. Findings the owner has reviewed and decided to keep are recorded once, with a reason, and no longer reported; anything new, and any recorded entry that no longer matches anything, is reported.

**Why this priority**: Publication cannot be undone and the history is public with the package source. The audit is the gate that decides whether publishing is safe, and every other story only matters if it passes.

**Independent Test**: Build a temporary repository whose history plants one case of each kind (built at run time) and see the audit report each with commit, path and kind and exit with status 1; accept them in a copy of the audit data file and see exit status 0; run it on the real repository and review the report.

**Acceptance Scenarios**:

1. **Given** a history in which a commit added a session cookie, a GitLab token or a long hexadecimal string and a later commit removed it, **When** the audit runs, **Then** it reports each with the commit that added it, the path and the kind, and exits with status 1.
2. **Given** a history that ever tracked `aoc-data/`, `local/`, a `.env` file, `accounts.json`, `tokens.json` or `users.json`, **When** the audit runs, **Then** each is reported as a secret-bearing path, even when the file was later deleted; the `.env.example` template is not reported.
3. **Given** a history that contains a path such as `src/aoc/y2025/day_01.py`, `input.txt` or a saved `page.html` outside `docs/`, `tests/` and `specs/`, or one of the private terms, **When** the audit runs, **Then** each is reported with its kind (*puzzle material* or *private term*); a source file merely named after puzzles, such as `cache/puzzle.py`, is not reported.
4. **Given** lock-file hashes written as `sha256:` followed by hexadecimal text, **When** the audit runs, **Then** they are not reported.
5. **Given** a finding the owner has accepted in the audit data file with a reason, **When** the audit runs, **Then** that finding is not reported; **and** an entry that matches nothing in the history is itself reported as stale, so the file never keeps unexplained exceptions.
6. **Given** any run, **When** the report is read, **Then** no line contains the text that matched, only the short commit id, the path and the kind.
7. **Given** any run, **When** it ends, **Then** the repository, its branches, its configuration and every remote are exactly as before: the audit only reads.
8. **Given** the real history, **When** the audit runs on the branch that completes this feature, **Then** it exits with status 0 and every accepted finding has a reason the owner reviewed.

---

### User Story 2 - The built package describes itself properly (Priority: P2)

Anyone who looks at the wheel or the source distribution, or at the package registry page, sees who made the package, where its project lives, what it is for, which Python and licence it needs, and a readable description taken from the README.

**Why this priority**: A published package without authors, links or a description is hard to trust or find. It is cheap to add and it is checked in the very files that will be uploaded, but it is useless before the audit has passed.

**Independent Test**: Build the wheel and the source distribution offline and read their metadata: every field below is present and correct, and the README is the long description.

**Acceptance Scenarios**:

1. **Given** the built wheel and source distribution, **When** their metadata is read, **Then** each names the author, the project address of the GitLab project (home page, repository, change log and issues), keywords, the Python 3.15 and MIT licence classifiers (and the existing operating-system classifier), and the README as the long description.
2. **Given** the source distribution, **When** its files are listed, **Then** it holds the README and the licence besides the files it already holds, and nothing from `tools/`, `tests/`, `specs/`, `docs/`, the solutions, the helpers or the data folder.
3. **Given** the wheel, **When** its files are listed, **Then** it still holds only the `aoc_framework` package and its metadata.
4. **Given** the metadata, **When** it is read, **Then** it contains no email address, token or private host name other than the project address.

---

### User Story 3 - Publish a release to the project's own registry, on purpose (Priority: P3)

After a release is merged to `main`, the owner starts one manual job in GitLab. It builds the package and uploads the wheel and the source distribution to the project's own package registry, using the credential the job already has; no one gives me or any file a token. Publishing the same version twice never replaces what was published; it fails visibly. Nothing else in the pipeline publishes anything, and the job never runs by itself.

**Why this priority**: It delivers the actual publication, but only after the history is clean and the package describes itself.

**Independent Test**: A repository test reads the CI file and checks that the job exists, is manual, runs only on `main`, uses no literal credential and echoes none; the CI file passes the GitLab lint. The upload itself is the owner's check after the merge.

**Acceptance Scenarios**:

1. **Given** the CI file, **When** it is read by a test, **Then** the `publish` job is manual, restricted to `main`, not part of merge request pipelines, does not block a merge, and contains no token, password or user name other than the one GitLab supplies to every job.
2. **Given** a pipeline on `main`, **When** nobody starts the job, **Then** nothing is uploaded; **and** the existing `lint` and `test` jobs run exactly as before.
3. **Given** the owner starts the job on `main`, **When** it succeeds, **Then** the wheel and the source distribution of the version in the project file are in the project's package registry.
4. **Given** that version is already in the registry, **When** the job runs again, **Then** it fails with the registry's refusal and the files already published are unchanged.
5. **Given** the job's log, **When** it is read, **Then** it shows no credential.
6. **Given** the CI file, **When** `/gl-ci lint` runs, **Then** GitLab accepts it.

---

### User Story 4 - The rules and instructions match what is now allowed (Priority: P4)

The constitution says that publishing to a registry needs its own amendment or decision. After this feature it says that publishing to the project's own GitLab package registry is permitted by a manual job, and that any other registry or remote still needs its own amendment. The README tells a reader how to install the package from the registry and from the Git address; the working agreements describe the release flow end to end; the deferred GitHub work is recorded as deferred.

**Why this priority**: The documents have to be true when the job exists, but they change no behaviour.

**Independent Test**: Read the constitution, the README and the working agreements: the permission, the two install routes and the flow are stated; tests that read the tracked documents pass.

**Acceptance Scenarios**:

1. **Given** the constitution, **When** it is read, **Then** it is version 3.1.0, only its publishing bullet and its version line differ from 3.0.0, and the bullet permits publishing to the project's own GitLab package registry by a manual job and still requires an amendment for any other registry or remote.
2. **Given** the README, **When** the install section is read, **Then** it gives the registry route (with the reader's own credentials, never a token in the text) and the Git route (a tagged version), and says which is for what.
3. **Given** the working agreements, **When** the release section is read, **Then** it gives the flow: write the entry, run the release script as a dry run and then apply it, merge the close-out, tag `vX.Y.Z` on `main` (optional, never deleted), start the manual job, install from the registry to check.
4. **Given** the project's task list, **When** it is read, **Then** the GitHub remote and its synchronisation are recorded as deferred, not done.

---

### User Story 5 - The first real use of the release script makes version 0.4.0 (Priority: P5)

Each feature is one minor release. In the close-out merge request of this feature, the release script bumps the version to 0.4.0 and adds the change-log entry, so the package that is published is the one this feature describes.

**Why this priority**: It closes the feature and exercises the release tooling for real, but it follows everything else.

**Independent Test**: Run the release script as a dry run and then apply it on the close-out branch: the version files, the lock file and the change log change together, and the guards for the version and the change log pass.

**Acceptance Scenarios**:

1. **Given** the close-out branch, **When** the release script runs with a summary of this feature, **Then** `aoc_framework.__version__`, the project file, the lock file and a new `0.4.0` entry of the change log agree.
2. **Given** the built wheel after the release, **When** its metadata is read, **Then** the version is 0.4.0.

---

### Edge Cases

- A secret was added and removed in the same branch, or only on a branch that was later deleted: the audit scans every commit reachable from every branch and tag, so it is still reported with the commit that added it.
- A merge commit: the audit scans the changes each commit brings to its first parent, so a secret that only appears in a merge resolution is found and nothing is counted twice.
- A binary file: it is checked by path only; its content is not decoded.
- A path with spaces, a newline or non-ASCII characters is handled and shown safely in the report.
- A very large history: the audit streams the history and never holds all of it in memory.
- An audit data file entry with no reason, no kind, or a pattern that matches every path is refused, so a broad exception cannot hide findings.
- The owner's private-term list is itself private data: it is kept in the audit data file, which is committed, so it holds only terms the owner already publishes in the documents, never a secret; the audit does not report that file for its own list. The full name and user name occur throughout the history as authorship, so the first report is long; they are accepted by path pattern with a reason, and the report states how many occurrences each accepted entry covered.
- The publish job runs on a branch other than `main`, in a merge request pipeline, or on a tag: it is not offered.
- The registry is unreachable or refuses the upload: the job fails with the reason and leaves no partial state in the repository.
- The version in the project file differs from the newest change-log entry: the existing guard fails before anything is published.
- The README contains relative links: they are written so that the registry page and the repository both read sensibly, or the README states the project address.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The repository MUST have a history audit, started only by the owner, that scans every commit reachable from any ref the repository holds (local branches, remote-tracking branches and tags): the paths each commit touches and the lines it adds. It scans what the clone already holds and never fetches.
- **FR-002**: The audit MUST report four kinds of finding: token-like text (the three patterns of the shutdown snapshot, with lock-file hashes after `sha256:` not counted), secret-bearing path (`aoc-data/`, `local/`, `.env` files other than the template, `accounts.json`, `tokens.json`, `users.json`), puzzle material (by path only: `src/aoc/y*/day_*.py`, `input*.txt`, `*.input`, and `*.html` outside `docs/`, `tests/` and `specs/`; no content guessing) and private term (the email address, the host name and its short form, the full name and the user name of the Terms section).
- **FR-003**: Every finding MUST be reported as the short commit id, the path and the kind, and the report MUST NEVER contain the text that matched, a token, an email address or a host name.
- **FR-004**: The audit MUST end with status 0 when there is no unaccepted finding and no stale entry, with status 1 when there is at least one, and with status 2 for a bad argument; a one-line summary gives the counts.
- **FR-005**: The audit MUST be read-only: it MUST NOT write to the repository, change any branch, tag, remote or configuration, contact any remote, or read `aoc-data/`, `.env` files or conversation transcripts.
- **FR-006**: The audit MUST use one audit data file, committed and reviewed, for the private-term list and the accepted findings; each accepted finding names its kind and a path pattern and carries a written reason, and applies to every commit (there is no commit limit); an entry with no reason, no kind or a pattern that matches every path is refused; an entry that matches nothing in the history is reported as stale.
- **FR-007**: The audit MUST be a repository tool in `tools/` under the existing rules for tools (standard library only, not part of the package, tested in `tests/tools`), and MUST reuse the scan patterns of the shutdown snapshot rather than copy them.
- **FR-008**: The audit MUST pass on the real history of the branch that completes this feature, with every accepted finding reviewed by the owner.
- **FR-009**: The wheel and the source distribution MUST carry the author, the project address (home page, repository, change log and issues), keywords, the Python 3.15 and MIT licence classifiers besides the existing operating-system classifier, and the README as the long description; a test MUST check each in the built files.
- **FR-010**: The source distribution MUST hold the README and the licence besides what it holds today and MUST NOT hold anything from `tools/`, `tests/`, `specs/`, `docs/`, the solutions, the helpers or the data folder; the wheel MUST still hold only the framework package and its metadata. The decision about the change log (it stays out of the archive and is linked by address) MUST be recorded.
- **FR-011**: The package metadata MUST NOT contain an email address, a token or a private host name other than the project address.
- **FR-012**: The CI file MUST have a `publish` job that builds the package and uploads the wheel and the source distribution to the project's own GitLab package registry using only the credential GitLab supplies to every job.
- **FR-013**: The `publish` job MUST be manual, MUST be offered only on `main` (not on other branches, merge request pipelines or tags), MUST NOT block a merge, and MUST NOT run unless the owner starts it.
- **FR-014**: The `publish` job MUST NEVER overwrite a published version: a repeated publication of the same version MUST fail visibly and leave the published files unchanged.
- **FR-015**: No token, password or user name other than the one GitLab supplies to every job MUST appear in the repository, the CI file or the job log; the owner is never asked for a token and no variable is created by the assistant.
- **FR-016**: A repository test MUST read the CI file and check FR-012, FR-013 and FR-015 (the job exists, is manual, is restricted to `main`, uses no literal credential and echoes none), and the existing `lint` and `test` jobs MUST stay as they are; the CI file MUST pass the GitLab lint.
- **FR-017**: The constitution MUST be amended to version 3.1.0: only the "published to a registry requires its own amendment or decision" bullet of the Additional Constraints and the version line change; the new bullet permits publishing to the project's own GitLab package registry by the manual job and requires an amendment for any other registry or remote.
- **FR-018**: The README MUST have an install section giving the registry route (with the reader's own credentials, never a token written in the text) and the Git route (a tagged version); the working agreements MUST describe the release flow end to end (summary file, release script as a dry run and then applied, merge of the close-out, tag `vX.Y.Z` on `main`, manual job, install to check); the project's task list MUST record the GitHub remote and its synchronisation as deferred.
- **FR-019**: The release MUST be made with `tools/release.py` in the close-out merge request: version 0.4.0, the change-log entry and the lock file together, with the guards for the version and the change log passing.
- **FR-020**: Every rule that stays MUST stay: no network and no real registry in tests, owner-only handling of secrets unchanged, the boundary guards of feature 005 green, coverage at least 90% over `src` and `tools`, the call-by-keyword guard of feature 006 green, and no change to cache layouts, account rules or site rules.

### Key Entities

- **Finding**: a short commit id, a path and a kind. It never holds the matching text.
- **Audit data file**: the private-term list and the accepted findings (kind, path pattern, reason).
- **Audit report**: the list of unaccepted findings and stale entries, and a one-line summary with counts.
- **Package metadata**: the author, project address, keywords, classifiers, README and version carried by the wheel and the source distribution.
- **Publish job**: the manual job that uploads one version to the package registry.
- **Release**: a version, a change-log entry and a lock file that agree.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a temporary repository with one planted case of each of the four kinds (including a secret added and later removed), the audit reports all of them, each as commit, path and kind, with status 1; with the same cases accepted it ends with status 0; no report line contains matching text.
- **SC-002**: On the real history, the audit scans 100% of the commits of every branch and tag and ends with status 0, and every accepted finding has a reason the owner has reviewed.
- **SC-003**: The audit leaves the repository byte-for-byte unchanged (a check of the work tree and of the references before and after) and finishes on the current history, about 200 commits, in under one minute.
- **SC-004**: The built wheel and source distribution carry the 8 metadata items of FR-009 and the README as the long description; the source distribution holds exactly the README, the licence and what it held before; the wheel holds only the framework package.
- **SC-005**: A test reads the CI file and confirms the publish job is manual, restricted to `main` and free of literal credentials, in 100% of the checks of FR-016, and GitLab's lint accepts the file.
- **SC-006**: After the owner starts the job on `main` once, a fresh environment installs version 0.4.0 from the project's package registry and imports the package; starting the job a second time fails and leaves the published files unchanged.
- **SC-007**: The tracked files, the CI file and a job log contain no token-like text (the three scan patterns print nothing).
- **SC-008**: The constitution is 3.1.0 with exactly the two permitted differences; the README and the working agreements contain the install routes and the release flow; the task list records the deferred GitHub work.
- **SC-009**: Version 0.4.0 appears identically in the package, the project file, the lock file and the newest change-log entry, and the guards for the version and the change log pass.
- **SC-010**: All existing checks stay green: lint, type check, the full test suite with coverage of at least 90% over `src` and `tools`, the boundary guards and the keyword guard.

## Assumptions

- **Scope decided by the owner (2026-11-28)**: nothing leaves the local GitLab; the history is kept (audited, not rewritten); the registry is this project's own GitLab package registry. GitHub (TODO-011 and TODO-012), PyPI and TestPyPI are not part of this feature.
- The audit is run by the owner and is never part of a merge request pipeline or a background job; a later feature may add it to CI.
- The package metadata names the author by name only; the owner's email is not put in the metadata (it is already a documented setting of the framework, but publishing it in a package index is a separate choice).
- The project address is the GitLab project at `gitlab.rotthoff.home`; the change-log address points at the change log in the repository.
- The early tracked solution (`src/aoc/y2025/day_01.py`), the owner's contact email and name in the documents and the private host name are expected to appear in the first audit report; whether to accept them is the owner's decision at review (FR-008), and acceptance needs a written reason. A history rewrite to remove them is out of scope.
- GitLab's package registry refuses a second upload of the same version of a Python package; the "never overwrite" rule relies on that and the job adds no deletion of its own.
- The registry install route needs the reader's own GitLab credentials; the README shows how to supply them without writing a token into the text.
- The release script of the earlier release-tooling work is used as it is; the version and the change-log guards stay as they are.
- A tag `vX.Y.Z` on `main` after the merge is optional (working agreements, section 7); the Git install route in the README relies on the tag the owner creates.
- The deferred acceptance run of feature 005 stays deferred; this feature adds no acceptance run, and the owner's check of the real upload and install (SC-006) is recorded only from the owner's report.
