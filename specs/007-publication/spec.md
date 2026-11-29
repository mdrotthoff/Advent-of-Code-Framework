# Feature Specification: Publication Readiness

**Feature Branch**: `007-000-publication`

**Created**: 2026-11-28

**Status**: Implemented

**Input**: User description: "Feature 007: publication readiness (package `aoc_framework`, features 001 to 006 unchanged for callers). A read-only, tested history audit script in `tools/` that scans every commit of every branch for token-like text, tracked secret-bearing paths, puzzle solutions, text and inputs, and private data, and reports commit, path and kind, never the text; findings are accepted only through one reviewed allow-list file; exit 0 clean, 1 findings. The package metadata of a publishable distribution, checked in the built wheel and sdist by tests. A manual, main-only CI job `publish` that uploads the built wheel and sdist to the project's own GitLab package registry with the job token; an already published version is never overwritten. A constitution amendment (MINOR, 3.1.0). Documents: README install section, the release flow, TODO-011/012 recorded as deferred. The release 0.4.0 made with `tools/release.py` in the close-out merge request. Out of scope: GitHub or any remote outside GitLab, PyPI or TestPyPI, a history rewrite, the solution runner (008), progress tracking (009)."

## Terms

- **History audit**: a read-only check, started by the owner, of everything the repository's history contains: every commit reachable from any ref the repository holds (local branches, remote-tracking branches and tags), both the paths it touches and the lines it adds.
- **Finding**: one thing the audit reports, named by the short commit id, the path and the kind of match. A finding never shows the matching text.
- **Kind**: the class of a finding: *token-like text* (the patterns shared with the shutdown snapshot: a session cookie, a GitLab token of the `glpat-`, `glcbt-`, `gldt-` or `glrt-` families, a GitHub token (`ghp_` and its siblings), a PEM private-key header, a URL with embedded credentials, and a long hexadecimal string that is not a lock-file hash entry; looked for in added lines, in commit messages and in annotated-tag messages), *secret-bearing path* (a path component named `aoc-data` or `local` at any depth, `.env` files other than the template, `accounts.json`, `tokens.json`, `users.json`), *puzzle material* (a path that is a puzzle solution, input or saved page: `src/aoc/y*/day_*.py`, and the file names `input`, `input*.txt`, `*.input`, `*.in`, `puzzle_input*` and `day*.txt` at any depth, and `*.html` at any depth except under the top-level folders `docs/`, `tests/` and `specs/`) and *private term* (one of the owner's private terms, found in an added line or in a path: the host name `gitlab.rotthoff.home` and its short form `rotthoff.home`, the full name David Rotthoff and the user name `mdrotthoff`; the owner's email address is deliberately not a private term, as most packages publish one).
- **Audit data file**: the one reviewed, committed file that holds the private-term list and the accepted findings (the allow-list). Nothing is accepted anywhere else. An accepted finding names a kind, a path, a reason and a ceiling on the occurrences it covers (required except for a private-term pattern), and applies to every commit; only a *private term* entry may use a path pattern (a wildcard), the other three kinds name one exact path.
- **Accepted finding**: a finding the owner has reviewed and allowed, with a written reason, in the audit data file.
- **Package registry**: the Python package index that the project's own GitLab project provides (`gitlab.rotthoff.home`). It is the only registry this feature publishes to.
- **Publish job**: the manual continuous-integration job that uploads the built wheel and sdist to the package registry.
- **Release**: a new version of the package, made with `tools/release.py`: the version bump, the change-log entry and the lock file together.

## Clarifications

### Session 2026-11-28

- Q: Which terms does the audit treat as private data? → A: The private host name (with its short form), the full name and the user name (originally also the email address; see the review bullets). Because the name and user name are authorship and appear throughout the history, their occurrences are expected to be accepted by path pattern, each with a reason.
- Q: How does the audit recognise puzzle material? → A: By path only, with a precise set: `src/aoc/y*/day_*.py` (solutions), `input*.txt` and `*.input` (inputs), and `*.html` outside `docs/`, `tests/` and `specs/` (saved pages); no content guessing.
- Q: How narrowly is an accepted finding scoped? → A: By kind, path pattern and a written reason, applying to every commit; there is no commit limit (superseded in part by the review bullets: wildcards only for a private term).
- Q (independent review, same day): How wide may the path of an accepted finding be, and are messages scanned? → A: Wildcards only for a private term (token-like text, secret-bearing path and puzzle material name one exact path, so a future secret under a broad pattern is never silently accepted); commit messages and annotated-tag messages are scanned with the token patterns only (private terms are authorship and appear in messages by design).
- Q (independent review, owner decision): Is the owner's email address private data? → A: No: it is generally published by packages. It is removed from the private terms, the README and the documents may keep it, and the package author field carries the name and the email.
- Q (independent review, owner decision): May a token pattern in a commit or annotated-tag message be accepted? → A: Never: such a finding cannot be accepted in the data file and always stops the feature (a history rewrite is out of scope).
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
8. **Given** the real history, **When** the audit runs before each commit with the staged option (it covers the history and the commit being made) and again on `main` after the merge (it covers the whole history and must end with status 0 before the publish job is started), **Then** each run exits with status 0 and every accepted finding has a reason the owner reviewed.
9. **Given** staged changes and a proposed commit message, **When** the audit runs with the staged option, **Then** the report includes the findings of the staged changes and of the message as one more commit, so that a gate sees the commit it guards (and a token in the proposed message is caught before the commit exists).
10. **Given** a path that contains a private term or a token, **When** the owner runs the audit with the explicit reveal option in their own terminal, **Then** that path is shown unredacted for review; the default report, the gates and CI never reveal it.

---

### User Story 2 - The built package describes itself properly (Priority: P2)

Anyone who looks at the wheel or the source distribution, or at the package registry page, sees who made the package, where its project lives, what it is for, which Python and licence it needs, and a readable description taken from the README.

**Why this priority**: A published package without authors, links or a description is hard to trust or find. It is cheap to add and it is checked in the very files that will be uploaded, but it is useless before the audit has passed.

**Independent Test**: Build the wheel and the source distribution offline and read their metadata: every field below is present and correct, and the README is the long description.

**Acceptance Scenarios**:

1. **Given** the built wheel and source distribution, **When** their metadata is read, **Then** each names the author, the project address of the GitLab project (home page, repository, change log and issues), keywords, the Python 3.15 classifier (besides the existing operating-system classifier) and the MIT licence as the standard licence expression, and the README as the long description.
2. **Given** the source distribution, **When** its files are listed, **Then** it holds the README and the licence besides the files it already holds, and nothing from `tools/`, `tests/`, `specs/`, `docs/`, the solutions, the helpers or the data folder.
3. **Given** the wheel, **When** its files are listed, **Then** it still holds only the `aoc_framework` package and its metadata.
4. **Given** the metadata, **When** it is read, **Then** it contains no token, and the private terms appear only in the author, author-email, project-address and README-body fields; and none of the package files in either archive contains a token or a private term.

---

### User Story 3 - Publish a release to the project's own registry, on purpose (Priority: P3)

After a release is merged to `main`, the owner starts one manual job in GitLab. It builds the package and uploads the wheel and the source distribution to the project's own package registry, using the credential the job already has; no token is written in any file and no one has to hand one over. Publishing the same version twice never replaces what was published; it fails visibly. Nothing else in the pipeline publishes anything, and the job never runs by itself.

**Why this priority**: It delivers the actual publication, but only after the history is clean and the package describes itself.

**Independent Test**: A repository test reads the CI file and checks that the job exists, is manual, runs only on `main`, uses no literal credential and echoes none; the CI file passes the GitLab lint. The upload itself is the owner's check after the merge.

**Acceptance Scenarios**:

1. **Given** the CI file, **When** it is read by a test, **Then** the `publish` job is manual, restricted to `main`, not part of merge request pipelines, does not block a merge, and contains no token, password or user name other than the one GitLab supplies to every job.
2. **Given** a pipeline on `main`, **When** nobody starts the job, **Then** nothing is uploaded; **and** the existing `lint` and `test` jobs run exactly as before.
3. **Given** the owner starts the job on `main`, **When** it succeeds, **Then** the wheel and the source distribution of the version in the project file are in the project's package registry.
4. **Given** that version is already in the registry, **When** the job runs again, **Then** it fails at the pre-flight registry check, before anything is sent, and the files already published are unchanged.
5. **Given** the job's log, **When** it is read, **Then** it shows no credential.
6. **Given** the CI file, **When** `/gl-ci lint` runs, **Then** GitLab accepts it.

---

### User Story 4 - The rules and instructions match what is now allowed (Priority: P4)

The constitution says that publishing to a registry needs its own amendment or decision. After this feature it says that publishing to the project's own GitLab package registry is permitted by a manual job once the history audit has passed, and that any other registry or remote still needs its own amendment. The README tells a reader how to install the package from the registry and from the Git address; the working agreements describe the release flow end to end; the deferred GitHub work is recorded as deferred.

**Why this priority**: The documents have to be true when the job exists, but they change no behaviour.

**Independent Test**: Read the constitution, the README and the working agreements: the permission, the two install routes and the flow are stated; tests that read the tracked documents pass.

**Acceptance Scenarios**:

1. **Given** the constitution, **When** it is read, **Then** it is version 3.1.0, only its publishing bullet and its version line differ from 3.0.0, and the bullet permits publishing to the project's own GitLab package registry by a manual job, only after the history audit passes, and still requires an amendment for any other registry or remote.
2. **Given** the README, **When** the install section is read, **Then** it gives the registry route (with the reader's own credentials, never a token in the text) and the Git route (a tagged version), and says which is for what.
3. **Given** the working agreements, **When** the release section is read, **Then** it gives the flow: write the entry, run the release script as a dry run and then apply it, merge the close-out, tag `vX.Y.Z` on `main` (optional, never deleted), start the manual job, install from the registry to check.
4. **Given** the project's task list, **When** it is read, **Then** the GitHub remote and its synchronisation are recorded as deferred, not done; the tracked working agreements record the deferral and a test checks it, while the untracked task list is owner-verified.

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
- A merge commit: the audit scans only the lines of a merge that differ from every parent, so a secret that only appears in a merge resolution is found and nothing from the merged branch is replayed or counted twice.
- A path that itself contains a private term or a token (a file named after the owner, for instance): the report shows it as a redacted path, so the report never reveals what it found; the accepted entry still matches the real path.
- An empty repository, an unborn `HEAD` with other branches, a detached `HEAD`, or a working-tree file named `HEAD`: the audit handles each (it adds `HEAD` to the revisions only when it resolves and always ends the revision list with `--`); an empty repository reports 0 commits.
- A tag of a tag of a blob or tree (which `git log` cannot show): every ref is peeled to its final object, and a final object that is not a commit is a hard stop; the message of every tag on a chain is scanned.
- A token pattern in a commit or annotated-tag message is a hard stop, not an acceptable finding: the repository cannot be published while one exists in its history, and a rewrite of history or another publication strategy would need a new decision (a message is checked before it is committed, see the staged option).
- A shallow or partial clone (its history is incomplete, so a clean report would be false, and a partial clone would fetch lazily): the audit refuses it and stops; so it does for a ref that points at an object that is neither a commit nor a tag (for example a tag on a blob), which a log cannot show.
- An accepted path that later receives more occurrences than its ceiling (a secret or puzzle text added at a path the owner had accepted): the audit fails with an over-the-limit line, so the acceptance cannot be abused silently.
- A clone that lacks some refs (a second machine, a deleted local branch): accepted entries for the missing refs look stale; the audit is meant for the full local clone and has an option that reports stale entries without failing.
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

- **FR-001**: The repository MUST have a history audit, started only by the owner, that scans every commit reachable from any ref the repository holds (local branches, remote-tracking branches and tags): the paths each commit touches, the lines it adds and its message, and the messages of annotated tags. An option audits the commit about to be made as well (the staged changes and the proposed commit message), so that a gate sees the commit it guards. It scans what the clone already holds and never fetches; it refuses (a hard stop) a shallow or partial clone, whose history is incomplete, and a ref that points at an object that is neither a commit nor a tag.
- **FR-002**: The audit MUST report four kinds of finding: token-like text (the patterns shared with the shutdown snapshot, with the 64-character hashes of lock-file `hash = "sha256:…"` entries not counted; in added lines, commit messages and annotated-tag messages), secret-bearing path (a path component named `aoc-data` or `local` at any depth, `.env` files other than the template, `accounts.json`, `tokens.json`, `users.json`), puzzle material (by path only: `src/aoc/y*/day_*.py`, the file names `input`, `input*.txt`, `*.input`, `*.in`, `puzzle_input*` and `day*.txt` at any depth, and `*.html` at any depth except under the top-level folders `docs/`, `tests/` and `specs/`; no content guessing) and private term (the host name and its short form, the full name and the user name of the Terms section: a case-insensitive substring of one added line or one path, never matched across lines; variants such as "Rotthoff, David" are a known limit).
- **FR-003**: Every finding MUST be reported as the commit id (the tag object's id for an annotated-tag message), the path (none for a message finding) and the kind, and the report MUST NEVER contain the text that matched, a token, a host name, a name or a user name from the private-term list; a path that itself matches a private term or a token pattern is shown redacted unless the owner passes the explicit reveal option in their own terminal (never in a gate, in CI or in a test of the default report).
- **FR-004**: The audit MUST end with status 0 when there is no unaccepted finding and no stale entry, with status 1 when there is at least one, or when git cannot be run on the repository, and with status 2 for a bad argument, a missing or invalid data file; a one-line summary gives the counts, where the number of findings counts the unaccepted findings including message findings.
- **FR-005**: The audit MUST be read-only: it MUST NOT write to the repository, change any branch, tag, remote or configuration, contact any remote, or read `aoc-data/`, `.env` files or conversation transcripts.
- **FR-006**: The audit MUST use one audit data file, committed and reviewed, for the private-term list and the accepted findings; each accepted finding names its kind and a path, carries a written reason and a ceiling `max_occurrences` on how many occurrences it covers (required for every kind except a private-term pattern, where omitting it means unbounded), and applies to every commit; an *occurrence* is one finding (commit, kind, path) that the entry covers, so a second secret line in a commit that is already counted is not counted (a known limit of the ceiling); an entry that covers more occurrences than its ceiling fails the audit (only the over-the-limit line is reported for it), so a secret or puzzle text added later at an accepted path is not accepted silently; only a private-term entry may use a path pattern, the other three kinds name one exact path; an entry with no reason, no kind, a wildcard on a kind that does not allow one, a missing required ceiling, a pattern that matches one of a fixed set of probe paths (so `*`, `**` and `**/*` are refused, and so is a pattern that covers the framework's own source) or a `**` that is not a whole path component is refused; an entry that matches nothing in the history is reported as stale, and an option reports stale entries without failing for a clone that lacks refs; a token pattern in a commit or tag message can never be accepted (the data file has no way to name a message), so such a finding always fails the audit.
- **FR-007**: The audit MUST be a repository tool in `tools/` under the existing rules for tools (standard library only, not part of the package, tested in `tests/tools`), and MUST reuse the scan patterns of the shutdown snapshot rather than copy them.
- **FR-008**: The audit MUST pass on the real history, with every accepted finding reviewed by the owner: before each commit it passes over the history and the commit being made (the staged option), and on `main` after the merge it passes over the whole history, including the merge commits that GitLab generated, which MUST be true before the publish job is started.
- **FR-009**: The wheel and the source distribution MUST carry the author (name and email), the project address (home page, repository, change log and issues), keywords, the Python 3.15 classifier besides the existing operating-system classifier, and the MIT licence as the standard licence expression (no separate licence classifier: it is deprecated beside the expression), and the README as the long description; a test MUST check each in the built files.
- **FR-010**: The source distribution MUST hold the README and the licence besides what it holds today and MUST NOT hold anything from `tools/`, `tests/`, `specs/`, `docs/`, the solutions, the helpers or the data folder; the wheel MUST still hold only the framework package and its metadata. The decision about the change log (it stays out of the archive and is linked by address) MUST be recorded.
- **FR-011**: The package files in both archives MUST contain no token and none of the private terms; the metadata (including the long description) MUST contain no token and may contain the private terms only in the author, author-email, project-address and README-body fields (the author's email address is allowed everywhere).
- **FR-012**: The CI file MUST have a `publish` job that builds the package, checks first that this version is not already in the registry (a pre-flight registry check that fails closed), and uploads the wheel and the source distribution to the project's own GitLab package registry using only the credential GitLab supplies to every job (the one exception is the registry check's optional fallback described in FR-015).
- **FR-013**: The `publish` job MUST be manual, MUST be offered only on `main` (not on other branches, merge request pipelines, tags or scheduled pipelines), MUST NOT block a merge, MUST NOT run unless the owner starts it, and MUST be tied to the tested, current commit: it needs the `lint` and `test` jobs, fails unless its commit is the tip of `main`, and cannot run twice at once. A read-only manual `registry_probe` job (same rules, no upload) lets the owner prove the job token's package-list permission before the release.
- **FR-014**: The `publish` job MUST NEVER overwrite a published version: a repeated publication of the same version MUST fail visibly at the pre-flight registry check, before anything is sent, and leave the published files unchanged.
- **FR-015**: No token, password or user name other than the one GitLab supplies to every job MUST appear in the repository, the CI file or the job log, and the assistant creates no variable and never sees a token. The one exception is a fallback the owner may choose: if the job token may not list packages, the owner creates a read-only project token, stores it as a protected, masked CI variable `REGISTRY_CHECK_TOKEN`, and the registry check sends it instead; the CI file only ever references it and sets no value.
- **FR-016**: A repository test MUST read the CI file and check FR-012, FR-013 and FR-015 (the jobs exist, are manual, are restricted to `main` and non-scheduled pipelines, need `test`, use a resource group, use no literal credential, echo none and print the environment nowhere, and their script lines equal the expected lines), and the structure of the existing `lint` and `test` jobs MUST stay as it is; the CI file MUST pass the GitLab lint.
- **FR-017**: The constitution MUST be amended to version 3.1.0: only the "published to a registry requires its own amendment or decision" bullet of the Additional Constraints and the version line change; the new bullet says the distribution is built explicitly, locally or by the manual CI job, permits publishing to the project's own GitLab package registry by that job and only after the history audit passes with no unaccepted finding (an owner rule backed by the job's ties to the tested tip of the default branch, not enforced by CI), and requires an amendment for any other registry or remote.
- **FR-018**: The README MUST have an install section giving the registry route (with the reader's own credentials, never a token written in the text) and the Git route (a tagged version); the working agreements MUST describe the release flow end to end (summary file, release script as a dry run and then applied, merge of the close-out, tag `vX.Y.Z` on `main`, manual job, install to check); the project's task list MUST record the GitHub remote and its synchronisation as deferred.
- **FR-019**: The release MUST be made with `tools/release.py` in the close-out merge request: version 0.4.0, the change-log entry and the lock file together, with the guards for the version and the change log passing.
- **FR-020**: Every rule that stays MUST stay: no network and no real registry in tests, owner-only handling of secrets unchanged, the boundary guards of feature 005 green, coverage at least 90% over `src` and `tools`, the call-by-keyword guard of feature 006 green, and no change to cache layouts, account rules or site rules.

### Key Entities

- **Finding**: a short commit id, a path and a kind. It never holds the matching text.
- **Audit data file**: the private-term list and the accepted findings (kind, path or private-term pattern, reason, ceiling).
- **Audit report**: the list of unaccepted findings and stale entries, and a one-line summary with counts.
- **Package metadata**: the author, project address, keywords, classifiers, README and version carried by the wheel and the source distribution.
- **Publish job**: the manual job that uploads one version to the package registry.
- **Registry check**: the pre-flight step of the publish job that lists the package registry and fails if the version is already there or if the answer cannot be understood.
- **Release**: a version, a change-log entry and a lock file that agree.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a temporary repository with one planted case of each of the four kinds (including a secret added and later removed), the audit reports all of them, each as commit, path and kind, with status 1; with the same cases accepted it ends with status 0; no report line contains matching text.
- **SC-002**: On the real history, the audit scans 100% of the commits of every ref (its commit count equals the count that git reports for the same refs) and ends with status 0, before each commit over the history and the commit being made (the staged option) and on `main` after the merge over the whole history, and every accepted finding has a reason the owner has reviewed.
- **SC-003**: The audit leaves the repository byte-for-byte unchanged (a check of the work tree and of the references before and after) and finishes on the current history, about 210 commits, in under one minute.
- **SC-004**: The built wheel and source distribution carry the metadata items of FR-009 (author, four project addresses, keywords, the Python classifier, the licence expression) and the README as the long description; the source distribution holds exactly the README, the licence and what it held before; the wheel holds only the framework package; and a scan of every package file in both archives finds no token and no private term.
- **SC-005**: A test reads the CI file and confirms the publish job is manual, restricted to `main` and free of literal credentials, in 100% of the checks of FR-016, and GitLab's lint accepts the file.
- **SC-006**: After the owner starts the job on `main` once, a fresh environment installs version 0.4.0 from the project's package registry and imports the package; starting the job a second time fails and leaves the published files unchanged.
- **SC-007**: The tracked files, the CI file and a job log contain no token-like text (the scan patterns of the shutdown snapshot print nothing).
- **SC-008**: The constitution is 3.1.0 with exactly the two permitted differences; the README and the working agreements contain the install routes and the release flow; the tracked working agreements record the deferred GitHub work (tested) and the owner's task list records it too (owner-verified).
- **SC-009**: Version 0.4.0 appears identically in the package, the project file, the lock file and the newest change-log entry, and the guards for the version and the change log pass.
- **SC-010**: All existing checks stay green: lint, type check, the full test suite with coverage of at least 90% over `src` and `tools`, the boundary guards and the keyword guard.

## Assumptions

- **Scope decided by the owner (2026-11-28)**: nothing leaves the local GitLab; the history is kept (audited, not rewritten); the registry is this project's own GitLab package registry. GitHub (TODO-011 and TODO-012), PyPI and TestPyPI are not part of this feature.
- The audit is run by the owner and is never part of a merge request pipeline or a background job; a later feature may add it to CI.
- The package metadata names the author with name and email (owner decision of the review: the email is generally published by packages and is not private data).
- The project address is the GitLab project at `gitlab.rotthoff.home`; the change-log address points at the change log in the repository.
- The early tracked solution (`src/aoc/y2025/day_01.py`), the owner's name and user name in the documents and the private host name are expected to appear in the first audit report (the email is not a private term); whether to accept them is the owner's decision at review (FR-008), and acceptance needs a written reason. A history rewrite to remove them is out of scope.
- GitLab's own duplicate setting for the package registry cannot be read with the project token, so the "never overwrite" rule does not rely on it: the job's pre-flight registry check refuses a version that is already listed, and the job adds no deletion of its own (a failed second upload is recovered by hand, see the working agreements).
- The registry install route needs the reader's own GitLab credentials; the README shows how to supply them without writing a token into the text.
- The release script of the earlier release-tooling work is used as it is; the version and the change-log guards stay as they are.
- A tag `vX.Y.Z` on `main` after the merge is optional (working agreements, section 7); the Git install route in the README relies on the tag the owner creates.
- The deferred acceptance run of feature 005 stays deferred; this feature adds no acceptance run, and the owner's check of the real upload and install (SC-006) is recorded only from the owner's report.
