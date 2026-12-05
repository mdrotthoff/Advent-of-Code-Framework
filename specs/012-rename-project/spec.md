# Feature Specification: Project Rename and GitHub Hosting

**Feature Branch**: `012-000-rename-project`

**Created**: 2026-12-05

**Status**: In progress (enhancement: GitHub release files, User Story 5)

**Input**: User description: "Feature 012: project rename and GitHub hosting (package `aoc_framework`, distribution `advent-of-code-framework`, features 001 to 007 unchanged for callers). The project gets one name everywhere (the GitLab project renamed to Advent-of-Code-Framework with the path advent-of-code-framework, the local directory renamed to Advent-of-Code-Framework); a public GitHub repository mirrors the code by a manual push of `main` and tags after each merge; the published project site becomes GitHub once the mirror exists, carried by a new release 0.5.0; the rules (constitution 3.2.0, CLAUDE.md, working agreements, the GitLab skill rules) match. It folds in TODO-011 and TODO-012."

## Terms

- **Project name**: `Advent-of-Code-Framework`. The GitLab project path is `advent-of-code-framework`, under the same group as today; the distribution name (`advent-of-code-framework`) and the import name (`aoc_framework`) do not change.
- **Old address / new address**: the GitLab project address before and after the rename. GitLab keeps a redirect from the old address to the new one. The project number (and so the package registry address) does not change.
- **History records**: documents that describe the past and keep the old name on purpose: the specifications of features 001 to 007 under `specs/` and the user acceptance record.
- **Project site**: the four project addresses in the package metadata (home page, repository, change log, issues) that a reader of the package page follows.
- **Mirror**: a public repository on GitHub that holds the same commits, branches and tags as GitLab. GitLab is the only place where changes are made; the mirror is only ever pushed to.
- **Mirror push**: one explicit, approved push of `main` and the tags to the mirror, made by hand after a merge. It is never forced and never deletes a branch or a tag.
- **`github` remote**: the second git remote of the working copy that points to the mirror. `origin` stays the GitLab remote.
- **History audit**: the read-only check of the whole git history (`tools/history_audit.py`, feature 007). Its data file lists the private terms and the accepted findings.
- **Release files**: the wheel and the source distribution of one version exactly as the manual `publish` job uploaded them to the project's own GitLab package registry. Their copies on a GitHub Release are the same bytes (the same sha256), never a second build.
- **GitHub Release**: the GitHub page of one existing tag `vX.Y.Z` that carries the release files as attachments and the version's change-log entry as its notes.
- **Owner-only step**: a step that only the owner can do (a GitLab or GitHub setting or account action, a rename on disk, a credential). The assistant records its result only from the owner's report.

## Clarifications

### Session 2026-12-05 (owner decisions while planning this feature)

- Q: What is the new GitLab project name and path? → A: Name `Advent-of-Code-Framework`, path `advent-of-code-framework` (GitLab paths are lowercase); the old address redirects.
- Q: Public or private GitHub repository? → A: Public.
- Q: How is GitHub kept in step with GitLab (TODO-012)? → A: A manual push of `main` and tags after each merge, with approved text; no push mirror, no token stored on GitLab.
- Q: Which work is done before feature 008? → A: This feature comes before 008 (owner order).

### Session 2026-12-05 (clarification, owner answers)

- Q: Which GitHub account or organisation and repository name hold the mirror? → A: `mdrotthoff/Advent-of-Code-Framework` (the owner's own account).
- Q: What does the first mirror push carry? → A: Every branch and every tag; later pushes carry `main` and the new tags (another branch only on request).
- Q: Where does the Issues address in the package metadata point once GitHub exists? → A: To the GitHub repository's issues.

### Session 2026-12-05 (clarify skill)

- Q: Once the project site moves to GitHub, which addresses must the guard test require to agree? → A: Split by role: the project file's site addresses and the README project-address sentence agree with each other (GitLab before the move, GitHub after it); `CLAUDE.md`, the GitLab skill rules and the `origin` remote agree on the GitLab address; the test never mixes the two groups.
- Q: May the README name the old GitLab address in a sentence for owners of existing clones? → A: No: the README gives the remote update command with the new address only and says the old address redirects, without writing it out, so the search for the old address stays at 0 with no exception.

### Session 2026-12-05 (enhancement, owner decision after release 0.5.0)

- Q: Can the package also be on GitHub? → A: GitHub Packages has no Python registry, so the package cannot appear in the repository's "Packages" list. Instead the registry's own release files are attached to a GitHub Release of each tag (Route 1). This is part of feature 012, not a new feature; GitHub Actions stays off; the package does not change, so there is no version bump.
- Q: Who uploads the files? → A: The owner's logged-in `gh`; the assistant runs the exact, approved command, or the owner runs it. Versions 0.5.0 and 0.4.0 are back-filled; 0.3.0 has no tag and is skipped.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The project has one name everywhere (Priority: P1)

After the owner renames the GitLab project and the local directory, every place that names the project in a current (non-history) file uses the new name and address: the package metadata, the README, the working instructions, the GitLab skill rules, the `origin` remote and the audit data file. The old address still works because GitLab redirects it. A test keeps the addresses in the project file, the README and the rules in agreement, so a stale address is noticed.

**Why this priority**: The rename is the foundation. The mirror and the new project site both quote the project's address, so they would have to be redone if the name changed later.

**Independent Test**: With the GitLab project and the directory renamed, run the tests: the guard test reads the project file, the README and the rules and finds one address; a search of the tracked current files for the old address finds nothing; the audit exits 0.

**Acceptance Scenarios**:

1. **Given** the owner has renamed the GitLab project, **When** the tracked current files are read, **Then** the four project addresses in the project file, the README address sentence and Git install route, the `Remote:` line of `CLAUDE.md` and the project number and address in the GitLab skill rules all use the new address, and none of them uses the old one.
2. **Given** the history records, **When** the rename is done, **Then** they are unchanged (they describe the past).
3. **Given** the new address, **When** a test compares the two groups, **Then** the project file's site addresses and the README project-address sentence agree with each other, and `CLAUDE.md` and the GitLab skill rules agree on the GitLab address; **and** a change to one member of a group without the others fails the test. After the site moves to GitHub (story 3) the first group names GitHub and the second group still names GitLab.
4. **Given** the `origin` remote still points to the old address, **When** the owner approves, **Then** it is changed to the new address with one approved command, and `git fetch` works afterwards; before the change the old address still works through the redirect.
5. **Given** the directory was renamed, **When** the assistant restores the Claude project memory and plan files under the new directory name, **Then** the same memory entries and the current plan are available in the new location, and no token or private data is copied.
6. **Given** the audit data file names paths or terms of the old name, **When** the rename is done, **Then** the audit still exits 0 with no stale entry.

---

### User Story 2 - A public GitHub mirror holds the code (Priority: P2)

The owner creates a public GitHub repository. The working copy gets a second remote for it. After each merge to `main`, the owner can ask for a mirror push of `main` and the tags; the assistant shows the exact commands and text, and runs them only after approval. The history audit must exit 0 on `main` before the first push and before each later one, so nothing private or secret is published.

**Why this priority**: It delivers the hosting that the owner wants, but only after the project name is settled and the history is known to be clean.

**Independent Test**: After the owner creates the repository and approves the push, the mirror's `main` points to the same commit as GitLab's `main` and holds the same tags; no file, command or log shows a credential; the audit on `main` exited 0 at that commit.

**Acceptance Scenarios**:

1. **Given** the owner has created the public repository and given its address, **When** the owner approves the command, **Then** a `github` remote is added and `origin` is unchanged.
2. **Given** `main` is merged on GitLab, **When** the audit runs on `main`, **Then** it exits 0 and the commit it audited is recorded; **and** a mirror push is only proposed after that.
3. **Given** a proposed mirror push, **When** the owner has not approved the exact text, **Then** nothing is pushed.
4. **Given** an approved mirror push, **When** it runs, **Then** it never forces, never deletes a branch or a tag, and afterwards the mirror's `main` and tags equal GitLab's.
5. **Given** any run of the mirror steps, **When** its commands, output and files are read, **Then** they contain no token, password or user name beyond what the owner's own environment supplies.
6. **Given** a merge request, a branch sync or a pipeline, **When** the GitLab skills run, **Then** they use `origin` only; a push to `github` is always its own approved action.

---

### User Story 3 - The project site is GitHub (Priority: P3)

Once the mirror exists, the package metadata's project site (home page, repository, change log, and the issues address as the owner decides) points to GitHub. A new release, 0.5.0, made with the release script in this feature's close-out merge request, carries the new addresses. The package itself is still published only to the project's own GitLab package registry, and the install route in the README keeps working.

**Why this priority**: It is the visible result for a reader of the package page, but it needs the mirror to exist and be correct first.

**Independent Test**: Build the package: its metadata shows the GitHub addresses and version 0.5.0; the tests that read the project file and the README pass; installing from the GitLab package registry still works.

**Acceptance Scenarios**:

1. **Given** the mirror exists and the audit has passed, **When** the project file is read, **Then** the home page, repository and change-log addresses name the GitHub repository (and the issues address as decided), and the README states the same.
2. **Given** the close-out, **When** the release script runs, **Then** the version, the lock file and the change log agree on 0.5.0, and the guards for the version and the change log pass.
3. **Given** versions 0.3.0 and 0.4.0 are already in the registry, **When** 0.5.0 is published, **Then** their files and metadata are unchanged; **and** only 0.5.0 carries the new addresses.
4. **Given** the README install section, **When** it is followed, **Then** the package installs from the project's own GitLab package registry as before; **and** no instruction publishes anywhere else.

---

### User Story 4 - The rules and documents match (Priority: P4)

The constitution says that publishing to any other registry or remote needs its own amendment. This feature amends it to version 3.2.0: a `github` remote is allowed for the code and the project site only, a distribution is still published only to the project's own GitLab package registry, and anything else needs its own amendment. The working instructions, the working agreements (the release flow gains the mirror push step) and the GitLab skill rules say the same, and tests read them.

**Why this priority**: The rules must be true when the remote exists, but they change no behaviour.

**Independent Test**: Read the constitution, `CLAUDE.md`, the working agreements and the skill rules: the permission, the unchanged limit on publishing and the mirror step are stated; the tests that read the tracked documents pass.

**Acceptance Scenarios**:

1. **Given** the constitution, **When** it is read, **Then** it is version 3.2.0 and only the publishing bullet and the version line differ from 3.1.0.
2. **Given** `CLAUDE.md`, **When** it is read, **Then** the rule "nothing leaves the project's own GitLab" is replaced by the new rule (a mirror push of code and tags to the public GitHub repository is allowed, by hand, approved, never forced; distributions and any other registry stay out), and the `Remote:` line shows the new address.
3. **Given** the working agreements, **When** the release section is read, **Then** the flow includes the audit before the first push, the mirror push after each merge and the tag, and the recovery when a push is refused.
4. **Given** the GitLab skill rules, **When** they are read, **Then** they say that `origin` is the only target of the skills and that a push to `github` needs its own approval.
5. **Given** the project's task list, **When** it is read, **Then** TODO-011 and TODO-012 are marked done by this feature (the untracked task list is owner-verifiable; the tracked documents record the decision and a test checks it).

---

### User Story 5 - The published files are on a GitHub Release (Priority: P5)

A reader who finds the project on GitHub sees each released version under "Releases", with the change-log entry as the notes and the wheel and the source distribution attached. The attached files are the very files that the GitLab registry holds (the same sha256), so installing from either place gives the same package, and installing from the release needs no credentials. A repository tool fetches the files from the registry, checks their hashes and writes the notes; the upload is one approved command that never creates a tag and never replaces a file; a second run of the tool checks what GitHub holds.

**Why this priority**: It adds a second, public download place after the rename, the mirror and the project site are done; nothing depends on it.

**Independent Test**: For one tagged version, run the tool's preparation against the registry, upload with the shown command, then run the tool's check: the release lists exactly the two files with the registry's hashes, and a fresh environment installs the wheel from the release address and imports the package with the right version.

**Acceptance Scenarios**:

1. **Given** a version that the publish job uploaded and whose tag is on both remotes, **When** the tool prepares it, **Then** it downloads exactly one wheel and one source distribution of that version, checks each sha256 against the registry's index, checks the version inside the wheel, writes the change-log entry as the notes and prints the upload command, and uploads nothing itself.
2. **Given** a registry file whose bytes do not match the index hash, or a missing tag, or no change-log entry, **When** the tool prepares it, **Then** it stops with one line naming the problem and prints no upload command.
3. **Given** the printed command, **When** it is shown, **Then** it names the existing tag with `--verify-tag`, the two files and the notes file, and contains no option that replaces, deletes or creates a tag.
4. **Given** an uploaded release, **When** the tool checks it, **Then** it reports success only when GitHub lists exactly the two files with the same names and sha256 as the registry's.
5. **Given** the constitution, `CLAUDE.md`, the working agreements, the skill rules and the README, **When** they are read, **Then** they allow the release files (constitution 3.3.0), describe the step and its never-list, and give the third install route; the tests that read them pass.

---

### Edge Cases

- The owner has renamed only the GitLab project, or only the directory: the old address still redirects, and the guard test and the audit work in either state; the steps are independent and may be done in either order.
- A clone or fork still points to the old address: it keeps working through the redirect, and the README shows how to update the remote with the new address only (it does not write the old address).
- The old address is used by something outside the repository (a bookmark, a script, a CI variable): the redirect covers the web and git use; nothing in the repository depends on the old address after the rename.
- The Claude project memory and plan files are stored under a folder named after the directory: after the directory rename a session starts with an empty memory until the assistant restores it; nothing is lost because the old folder is only copied, never deleted.
- The mirror push is refused (the repository is empty, a protection rule, an expired credential): nothing changes on GitLab; the push is reported and re-planned; no force is used.
- A new commit is merged after the audit: the next mirror push needs a new audit of that commit.
- The audit finds something (a token pattern in a commit message, a private term in an unaccepted path): the mirror push waits; this is the same hard stop as in feature 007.
- Published versions 0.3.0 and 0.4.0 name the old address in their metadata: they are never changed; only a new release carries the new addresses.
- The owner has not yet created the GitHub repository: the rename (stories 1 and 4's documents for the rename) is complete and shippable without the mirror; stories 2 and 3 wait.
- A GitHub Release for the tag already exists: the upload command fails; nothing is replaced (no `--clobber`, no delete); the owner decides on GitHub and the step is re-planned.
- The tag is not yet on GitHub: `--verify-tag` refuses the upload, so no tag is ever created on GitHub; the tag is pushed by the mirror push first.
- The registry has more than one wheel or source distribution for the version, or none: the tool stops; nothing is uploaded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After the owner renames the GitLab project, the tracked current files MUST name the project only by the new name and address: the project addresses and author data in the project file, the README address sentence and Git install route, `CLAUDE.md`, the GitLab skill rules and the audit data file. The README MUST show how to update an existing clone's remote with the new address only and MUST NOT write the old address. The history records MUST be left unchanged.
- **FR-002**: A test MUST read the project file, the README, `CLAUDE.md` and the GitLab skill rules and fail when the project-site addresses (project file and README project-address sentence) differ from each other, when the working-remote addresses (`CLAUDE.md` and the skill rules) differ from each other, or when a tracked current file still uses the old address; it MUST NOT require the two groups to be equal to each other.
- **FR-003**: The `origin` remote MUST be changed to the new address by one command that the owner approves; nothing else about the remote MUST change.
- **FR-004**: After the owner renames the local directory, the assistant MUST restore the Claude project memory and plan files under the new directory name by copying them, MUST NOT delete the old folder, and MUST NOT copy any credential.
- **FR-005**: The audit data file MUST stay valid after the rename: the audit MUST exit 0 with no finding and no stale entry, and the data-file guard test MUST pass.
- **FR-006**: The owner MUST create the public GitHub repository; the assistant MUST NOT create it or change any GitHub or GitLab setting. The repository is `Advent-of-Code-Framework` under the owner's own GitHub account (`mdrotthoff`).
- **FR-007**: A `github` remote MUST be added by an approved command; `origin` MUST remain the GitLab remote and the only target of the GitLab skills (`/gl-mr`, `/gl-sync`, `/gl-ci`, `/gl-issue`, `/gl-review`, `/gl-branch`).
- **FR-008**: A mirror push MUST happen only when the owner asks, with the exact commands shown and approved first, MUST NOT force, MUST NOT delete a branch or a tag, and MUST push only branches and tags that exist on GitLab. The first mirror push carries every branch and every tag (the audit has covered every ref); each later push carries `main` and the new tags (tags that GitLab lists and GitHub does not), and another branch only when the owner asks for it.
- **FR-009**: Before the first mirror push and before each later one, the history audit MUST exit 0 on `main`, the audited commit MUST be recorded, and the commit pushed MUST be that commit; every other ref that is pushed MUST be a ref the audit scanned (it covers every ref in the clone, run after the last fetch); a finding MUST stop the push.
- **FR-010**: No token, password or user name MUST appear in any tracked file, command, output or log of this feature; credentials MUST come only from the owner's own environment.
- **FR-011**: GitLab MUST remain the only place where changes are made; the mirror MUST only be pushed to.
- **FR-012**: Once the mirror exists and has passed the audit, the project file's home page, repository and change-log addresses MUST name the GitHub repository and the README MUST state the same; the issues address MUST point to the GitHub repository's issues. A test MUST read the project file and the README and check that the addresses agree.
- **FR-013**: A new release 0.5.0 MUST be made with `tools/release.py` in the close-out merge request, with the version, the lock file and the change-log entry in agreement; versions 0.3.0 and 0.4.0 MUST NOT be changed.
- **FR-014**: The project's own GitLab package registry MUST remain the only place a distribution is published (the GitHub Release files of FR-022 are copies of the files published there, not a second build or publication), and the README install route MUST keep working; no step of this feature publishes anywhere else.
- **FR-015**: The constitution MUST be amended to version 3.2.0: only the publishing bullet of the Additional Constraints and the version line change; the bullet allows a `github` remote for the code and the project site, keeps the limit that a distribution is published only to the project's own GitLab package registry, and requires its own amendment for anything else.
- **FR-016**: `CLAUDE.md`, the working agreements (the release flow with the audit, the mirror push, the tag and the recovery) and the GitLab skill rules (a second remote; a push to `github` is its own approved action) MUST be updated to match, and tests MUST read them.
- **FR-017**: Owner-only steps (the GitLab rename in the user interface, the directory rename, the GitHub repository creation, the credentials) MUST be recorded only from the owner's report; the assistant MUST NOT change a GitLab or GitHub setting.
- **FR-018**: Every commit of this feature MUST pass the staged history audit; the version MUST be changed only through the release script.
- **FR-019**: TODO-011 and TODO-012 MUST be recorded as done by this feature in the tracked working agreements.
- **FR-020**: Nothing in this feature MUST change a cache layout, an account rule or a site rule.
- **FR-021**: The constitution MUST be amended to version 3.3.0: only the publishing bullet (the files that the job published MAY also be attached, unchanged and with matching hashes, to the GitHub Release of their tag, by an approved, hand-run upload after the install check; nothing is built for GitHub and no tag is created there) and the version line change.
- **FR-022**: A repository tool (`tools/release_files.py`, standard library only) MUST, for one version, download exactly one wheel and one source distribution from the registry's simple index, check each sha256 against the index, check the version in the wheel metadata, require the tag on `origin`, write the change-log entry of that version as the notes, and print the exact upload command; it MUST NOT upload, tag or push anything, and MUST stop with one line naming the problem on any mismatch.
- **FR-023**: The upload MUST be one hand-run command that the owner approves (or runs), naming the existing tag with `--verify-tag`; it MUST NOT replace an asset (`--clobber`), delete a release or an asset, create a tag, or use GitHub Actions.
- **FR-024**: After an upload the tool MUST check, through GitHub's public interface and without credentials, that the release of the tag lists exactly the two files with the registry's names and sha256; the result is recorded.
- **FR-025**: Versions 0.5.0 and 0.4.0 MUST be back-filled this way; the package itself MUST NOT change and no version bump is made for this story.

### Key Entities

- **Project address**: the GitLab address of the project (old and new). One value in the working-remote group (`CLAUDE.md`, the skill rules, the `origin` remote). The project-site group (the project file and the README project-address sentence) names the same address until the site moves to GitHub, then names the GitHub address; each group agrees within itself.
- **Mirror**: the public GitHub repository. Holds the same commits and tags as GitLab `main` after a mirror push. Never written to by any other means.
- **Audited commit**: the commit of `main` that the history audit covered with exit status 0. A mirror push may only push this commit.
- **Project site**: the four addresses (home page, repository, change log, issues) in a release's metadata.
- **Release files**: the wheel and source distribution of one version, identical in the registry and on the GitHub Release of its tag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A search of the tracked current files (not the history records) for the old address finds 0 occurrences, and the address test passes.
- **SC-002**: A fresh clone from the new address builds the package, passes the whole test suite and installs the package, with no change to the instructions.
- **SC-003**: The history audit exits 0 on `main` before each mirror push; the audited commit and the pushed commit are the same in 100% of pushes.
- **SC-004**: After a mirror push, the mirror's `main` and tags equal GitLab's (the same commit ids), and no force and no deletion was used.
- **SC-005**: 0 credentials appear in any committed file or recorded output of this feature (the token scans and the audit print nothing).
- **SC-006**: The published metadata of version 0.5.0 shows the GitHub addresses and the version 0.5.0; versions 0.3.0 and 0.4.0 are byte for byte unchanged in the registry.
- **SC-007**: The constitution, `CLAUDE.md`, the working agreements and the skill rules agree: the tests that read them pass, and the constitution differs from 3.1.0 only in the named bullet and the version line.
- **SC-008**: Every owner-only step in the feature has a result recorded from the owner's own report.
- **SC-009**: For each back-filled version, the GitHub Release lists exactly two files whose sha256 equal the registry's, and a fresh environment installs the wheel from the release address and imports the package with that version.
- **SC-010**: 0 credentials appear in the tool, its output, the upload commands or any committed file of User Story 5.

## Assumptions

- The GitLab rename keeps the project number, so the package registry address, the CI jobs and the install route are unaffected; GitLab redirects the old address for the web and for git. This is verified by the owner after the rename.
- GitHub is a mirror and the project site: no GitHub Actions or other CI there, no migration of existing GitLab issues, no package registry there (GitHub Packages has no Python registry; User Story 5 attaches the registry's files to GitHub Releases instead), and no publishing to PyPI. Those are out of scope. Using GitHub issues for new reports is the owner's choice.
- The owner chooses the type of GitHub remote address (SSH or HTTPS) and sets up their own credentials; the assistant never sees them.
- The assistant never creates or configures a repository on GitHub or GitLab.
- GitHub branch protection and repository settings are the owner's choice and are not part of the feature's tests.
- The history audit already accepts the owner's name and the project's own addresses as published data (feature 007); the public mirror adds no new category of private data. A new finding stops the feature as before.
- The order of the work is the order of the stories: the renames first (the owner's GitLab and directory steps may be done in either order), then the mirror, then the project site and the release; each can be merged separately, and the rename alone is shippable.
- The default branch of the GitHub repository is `main` (the owner's setting); if it is not, the first push is re-planned before anything is pushed.
- The package registry install route stays on the project's own GitLab, which only the local network reaches; making the registry reachable from outside is out of scope.
- The next release is 0.5.0 (each feature is one minor release); the change-log entry lists what a package reader sees (the new project site addresses).
- The project directory name does not appear in the package or in any tracked current file other than the history records, so renaming it needs no code change; only the Claude project memory and plan files follow it.
- Features 001 to 007 are unchanged for callers; the solution runner (008) and progress tracking (009) come later.
