# Feature Specification: Multi-User Support

**Feature Branch**: `001-000-multi-user-support`

**Created**: 2026-11-07

**Status**: Draft

**Input**: User description: "As the owner of this workspace I want several Advent of Code accounts managed side by side so that puzzle inputs, answers, and submissions for each account stay separate. Users have a short local name. Each user's session token is stored locally and never appears in logs, errors, output, or git. Every operation that talks to Advent of Code or reads cached data names the user explicitly; there is no default or ambient user. Unknown users, missing tokens and expired tokens fail with clear messages that name the fix, and an explicit refresh flow lets the owner gather a new token through an assisted login in a real browser window (the owner signs in themselves and only the session cookie is read) and stores it for the right user only. Adding, listing, replacing, and removing users is possible, and removing a user never deletes another user's data."

## Clarifications

### Session 2026-11-07

- Q: When a user was added with a token that has never been checked against Advent of Code, how should a later refresh decide whether the new token belongs to the same account? → A: Learn on first verify: the account is recorded the first time a token is successfully verified (explicit check or first refresh), every later refresh is compared against it, and a refresh for a user with no recorded account simply records it.
- Q: When the owner adds a user or replaces a user's token, should the token be checked against Advent of Code immediately? → A: No. Adding or replacing a token only stores it, with no network access; the explicit check operation and the refresh flow verify tokens online.
- Q: What should happen when a user name contains upper-case letters, such as `Alex`? → A: Reject it with a message showing the allowed form; names are never converted, so uniqueness is an exact match.
- Q: What should happen when the token file exists but is empty, unreadable, or contains malformed content? → A: Refuse to continue with a clear message (no contents shown) and never overwrite, repair, or delete it automatically; a missing file simply means no users.
- Q: What should happen if two processes try to change the token file at the same moment? → A: Changes take an exclusive lock; if it cannot be taken within about 5 seconds the operation fails with a clear message and changes nothing.
- Q: (Raised by the owner, in addition to the five questions above.) Should the spec map a local user name to its sign-in provider and Advent of Code account name? → A: Yes, record and show all three details (sign-in provider, Advent of Code account name, account id), never the token: shown when listing users and in the message when a refresh is refused for belonging to a different account.

### Session 2026-11-08

- Q: If Firefox is still open when the plain-browser refresh finishes, what happens to the temporary profile folder that holds the live session? → A: The owner is given a short bounded time (about 60 seconds, with a clear message) to close the window; the folder is deleted once Firefox has exited; if Firefox has still not exited, the folder is kept (owner-only) and its path is printed with the instruction to delete it. A profile is never deleted out from under a running browser and a leftover is never hidden.
- Q: How does the owner choose between the automated browser and the plain browser window when starting a refresh? → A: The plain browser window is the default sign-in mode: an ordinary browser started without any automation control, with a new temporary profile, which works with every sign-in provider including Google. The automated browser remains available as an explicit opt-in, and it is the mode Google refuses. Behaviour verified earlier in the automated mode must be re-verified in the new default.
- Q: In the default plain-browser mode, does the refresh store the token as soon as the sign-in cookie appears, or only after the owner has closed the window? → A: As soon as the cookie appears, read from a snapshot (UAT-21 corrected the earlier assumption that the live cookie file could be read while Firefox runs: Firefox keeps it locked, so a direct read fails until Firefox exits; a private copy of the profile's cookie files, including the write-ahead log, does show the cookie shortly after the sign-in). The token is then verified and stored, and the tool closes the window itself; the owner is asked to close it only if it has not closed after a few seconds, under the bounded-wait rule above, so a completed sign-in is never lost and the owner is not made to wait.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep several accounts separate (Priority: P1)

The workspace owner registers more than one Advent of Code account under short local names (for example `alex` and `sam`). Whenever puzzle data is requested, the owner names which account it is for, and everything cached or submitted for that account stays separate from every other account, because puzzle inputs differ per account.

**Why this priority**: Without per-account separation nothing else matters; using the wrong account would return the wrong puzzle input or submit answers as the wrong person. This is the minimum viable slice.

**Independent Test**: Register two users with different tokens, request the same puzzle for each, and confirm that each receives and stores its own input, that each request carries only its own token, and that neither account's stored data is visible under the other.

**Acceptance Scenarios**:

1. **Given** two registered users, **When** both request the same puzzle, **Then** each gets a separate cached copy of its own input and neither copy overwrites the other.
2. **Given** two registered users, **When** a request is made for user A, **Then** that request carries only user A's token and never user B's.
3. **Given** a registered user, **When** a request is made without naming a user, **Then** the request is refused with an error that says a user must be named, and no ambient setting (such as a session value in the environment or a default user) is used instead.
4. **Given** a user name that is not registered, **When** a request is made for it, **Then** the request is rejected with a message listing the known user names.

---

### User Story 2 - Manage users and their tokens safely (Priority: P2)

The owner can add a user, list users, replace a user's token, and remove a user. Tokens are kept in a private local file that only the owner can read, and a token never shows up in logs, error messages, printed output, or version control.

**Why this priority**: Users must exist before they can be used, and the tokens are credentials; mishandling them is the main risk of this feature.

**Independent Test**: Add, list, replace, and remove users in an isolated data folder and inspect the resulting files and all captured output: tokens are present only in the private file, the file is readable only by its owner, and removing one user leaves the other user's token and data untouched.

**Acceptance Scenarios**:

1. **Given** an empty workspace, **When** the owner adds a user with a valid name and token, **Then** the user appears in the list of users and the token is stored in a file readable only by the owner, without contacting Advent of Code.
   1a. **Given** registered users where some tokens have been verified and some have not, **When** the owner lists users, **Then** each verified user is shown with its local name, sign-in provider (for example GitHub), Advent of Code account name, and account id, each unverified user is shown with its name and "not yet verified", and no token is ever shown.
2. **Given** a stored token file, **When** it is updated, **Then** the update is all-or-nothing, so an interruption never leaves a partly written or empty file.
3. **Given** two registered users, **When** the owner removes one, **Then** the other user's token and cached data are unchanged, and the removed user's cached data is kept unless the owner explicitly asks for it to be deleted.
4. **Given** a token value, **When** it appears in anything that would be logged, displayed, or raised as an error, **Then** only a short masked form (for example the last four characters) is shown, never the full token.
5. **Given** a name that is empty, too long, or contains unsupported characters, **When** the owner tries to add that user, **Then** it is rejected with a message describing the allowed form, and nothing is written.
6. **Given** a token already registered under another user, **When** the owner tries to add it under a second name, **Then** it is refused so two names can never silently share one account.

---

### User Story 3 - Recover from a missing or expired token with an assisted login (Priority: P3)

When a user's token is missing or has expired, the operation fails with a clear message that names the fix. The owner can then explicitly start a refresh for that user: a real browser window opens at the Advent of Code login page, the owner signs in themselves, and the new session token is picked up, checked, and stored for that user.

**Why this priority**: Tokens expire regularly, so recovery must be easy, but the earlier stories already make the feature usable with tokens supplied directly.

**Independent Test**: With a stand-in for the browser, run a refresh for a user whose token is expired and confirm the new token is verified, stored only for that user, and that the browser was closed; repeat for a timeout, for a login belonging to a different account, and for a run without a terminal or display.

**Acceptance Scenarios**:

1. **Given** a user whose token is expired, **When** an operation for that user is attempted, **Then** it fails with a message saying the token is expired (showing at most its last four characters) and naming the refresh step.
2. **Given** a user with no stored token, **When** an operation for that user is attempted, **Then** it fails with a message saying the token is missing and naming the refresh step.
3. **Given** the owner explicitly starts a refresh in an interactive terminal with a display, **When** the owner signs in within the time allowed, **Then** only the session cookie is read, its liveness and owning account are verified, and it is stored for that user.
4. **Given** the new token belongs to a different Advent of Code account than the account recorded for the user, **When** the refresh completes, **Then** it is refused and nothing is stored, unless the owner explicitly allowed an account change; the message names both accounts (sign-in provider and Advent of Code account name) so the owner sees who was expected and who signed in.
   4a. **Given** a user whose account has not been recorded yet (the token was never verified), **When** a refresh completes with a live token, **Then** the token is stored and its account is recorded as that user's account for all later comparisons.
5. **Given** the owner does not sign in within the time allowed, **When** the time runs out, **Then** the refresh stops with a timeout message and stores nothing.
6. **Given** a refresh that succeeds, times out, or fails for any reason, **When** it ends, **Then** the browser window has been closed (in the default mode the tool closed it, or, if it did not close within a few seconds, the owner has been asked to close it) and its temporary profile discarded, or, if the browser is still running after the bounded wait, the profile folder is kept owner-only and its path reported.
7. **Given** a run without an interactive terminal or without a display (for example tests, CI, or background code), **When** a refresh is requested, **Then** it fails with an explanatory error instead of opening anything.
8. **Given** any operation other than an explicit refresh request, **When** a token is missing or expired, **Then** no browser is ever opened automatically.
9. **Given** the default refresh mode, **When** the owner signs in with any provider, including Google, in the ordinary browser window, **Then** the session cookie is picked up as soon as it is available (without waiting for the window to be closed; it is read from a private copy of the profile's cookie files, because Firefox keeps the live file locked), verified, and stored for that user, the window is closed by the tool, and only that cookie is read, only from the temporary profile created for this sign-in.
10. **Given** the default refresh mode, **When** the owner closes the window before signing in, **Then** the refresh ends promptly with an error, stores nothing, and the temporary profile is deleted.
11. **Given** a refresh that has stored a token in the default mode, **When** the owner leaves the window open, **Then** the owner is asked to close it, the profile is deleted once the browser has exited within a short bounded time, and otherwise the folder is kept owner-only and its path is printed with the instruction to delete it.
12. **Given** the owner explicitly chooses the automated browser, **When** the owner picks Google, **Then** Google may refuse the sign-in, and the guidance names the default mode as the way to sign in with Google.

---

### Edge Cases

- The token file does not exist yet: this means there are no users. The token file exists but is empty, unreadable, or malformed: every operation stops with a clear message that does not reveal its contents, and the file is never replaced, repaired, or deleted automatically (the owner inspects, repairs, or removes it).
- The token file or its folder is readable by other accounts on the machine: this is detected and reported, or fixed to owner-only access when the file is rewritten.
- A name containing upper-case letters (for example `Alex`) is given: it is rejected with a message showing the allowed form, and nothing is written; names are never converted, so uniqueness is an exact match.
- A user is removed while their cached puzzle data exists: the data is kept by default so it is never lost by accident.
- Two operations try to change the token file at the same moment (for example from two terminals): one waits for the lock; if the lock is not available within 5 seconds, that operation fails with a clear message and changes nothing, and no entry is lost.
- The sign-in provider or account name cannot be determined from Advent of Code's response: the missing detail is shown as "unknown", verification still succeeds if the token is live and the account id is known, and nothing fails.
- The account name of a known account changes (the owner renamed their account): the next successful verification updates the recorded name; the account id and data area do not change.
- The owner closes the browser window before signing in: the refresh ends promptly with an error and stores nothing.
- The browser opens but the login lands on an Advent of Code account that already has a different local user name: the owner is told which existing name already holds that account, and nothing is stored.
- A token expires between verification and use: the next operation reports the expired token as described above.
- Advent of Code cannot be reached while verifying a new token: the refresh fails with a clear message and stores nothing.
- In plain-browser mode the owner leaves the browser window open after the sign-in: the cookie is still picked up as soon as it appears and the tool closes the window; if the window does not close within a few seconds the owner is given a short bounded time (about 60 seconds, with a clear message) to close it, the temporary profile folder is then deleted once Firefox has exited, and if Firefox is still running the folder is kept (owner-only) and its path is printed with the instruction to delete it, because it holds the live session.
- The owner picks Google in the automated browser (an explicit opt-in): Google refuses automated browsers ("This browser or app may not be secure"), so the sign-in cannot finish; the guidance and the closed-window and timeout errors name the default mode, which works with Google, and the providers that also work in the automated browser (GitHub, Reddit, and Twitter/X). The tool does not try to hide the automation.
- The browser cannot be started in the default mode (not installed, or not startable): the refresh fails with a short, clear message and stores nothing, and any temporary profile it created is removed.
- The sign-in cookie is not yet written when the owner finishes: the refresh keeps waiting within the bounded time; if the browser exits and the cookie is still not readable, the refresh ends as for a closed window.
- The owner never closes the window in the default mode: the token is already stored; after the bounded wait the profile folder is kept owner-only and reported (see FR-016).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let the owner register any number of users, each identified by a short local name, and keep each user's token, cached puzzle inputs, answers, and submission results separate from every other user's.
- **FR-002**: Every operation that contacts Advent of Code or reads a user's cached data MUST require the user to be named; the system MUST NOT fall back to a default user, a remembered user, or a session value supplied through the environment or a standalone token file.
- **FR-003**: A request made for one user MUST NOT send, read, or store any other user's token or data.
- **FR-004**: The system MUST reject unknown user names with a message that lists the known names, and MUST reject invalid names (empty, over 32 characters, or with any character other than lower-case letters, digits, hyphen, and underscore, or not starting with a letter, so upper-case letters are rejected rather than converted) before touching any file.
- **FR-005**: Users' tokens MUST be kept in a single private file inside the gitignored `aoc-data/` folder, readable only by the owner, and the folder that holds it MUST also be owner-only.
- **FR-006**: Updates to the token file MUST be all-or-nothing, so a crash or interruption never leaves it partly written, empty, or with another user's entry lost. An existing token file that is empty, unreadable, or malformed MUST stop every operation with a clear message (without revealing its contents) and MUST NOT be replaced, repaired, or deleted automatically; a missing token file simply means there are no users. Every change to the token file MUST take an exclusive lock first, so that two simultaneous changes never lose each other's entries; if the lock cannot be taken within 5 seconds, the operation MUST fail with a clear message and change nothing.
- **FR-007**: Tokens MUST never appear in full in logs, error messages, printed output, exception text, debug representations of users, or any file other than the private token file; where a token must be identified it is shown only as a masked short form. This includes messages produced by the upstream puzzle library.
- **FR-008**: The owner MUST be able to add a user, list users (each shown with its recorded account details, see FR-020, and never its token), replace a user's token, and remove a user, none of which contact Advent of Code (a token is stored as given and is verified only by the explicit check operation or the refresh flow); removing a user MUST NOT delete any other user's token or data, and MUST keep the removed user's cached data unless the owner explicitly requests its deletion.
- **FR-009**: The system MUST refuse to register a token that is already registered under a different name.
- **FR-010**: When a user's token is missing or expired, the operation MUST fail with a distinct, clear error that names the user, states whether the token is missing or expired, and names the refresh step; it MUST NOT prompt, open a browser, or try to recover automatically.
- **FR-011**: The owner MUST be able to explicitly request a token refresh for a named user, which opens a real browser window at the Advent of Code login page with a fresh temporary profile and waits for the owner to sign in. By default this is an ordinary browser window started without any automation control, so every sign-in provider works, including Google; the owner can instead explicitly choose an automated browser window, which providers such as Google refuse.
- **FR-012**: The refresh MUST only be possible in an interactive terminal with a display, and MUST fail with an explanatory error otherwise.
- **FR-013**: The refresh MUST wait a bounded time for the sign-in (default five minutes) and then stop with a timeout message without storing anything.
- **FR-014**: The refresh MUST read only the Advent of Code session cookie (in the default mode, from the temporary profile the tool created for this sign-in; the owner's own browser profile MUST never be read and no other cookie MUST be selected), MUST never read, store, or type the owner's sign-in credentials for the identity provider, and MUST never echo or log the token.
- **FR-015**: Before storing a refreshed token, the system MUST verify that it is accepted by Advent of Code and that it belongs to the same Advent of Code account as the account recorded for the user; a token from a different account MUST be refused unless the owner explicitly allows an account change, and the refusal message MUST name both the recorded and the found account (sign-in provider and Advent of Code account name, never the token). The user's account is recorded the first time any of the user's tokens is successfully verified (an explicit check or a refresh); when no account is recorded yet, a successfully verified refreshed token is stored and its account is recorded.
- **FR-016**: The refresh MUST always close the browser and discard its temporary profile, whether it succeeds, times out, is refused, or fails. In the default mode the refresh closes the window itself once the cookie is captured and, only if it does not close within a few seconds, asks the owner to close it and waits a short bounded time (about 60 seconds), deletes the profile once the browser has exited, and otherwise keeps the profile folder owner-only and prints its path with the instruction to delete it, because it holds the live session.
- **FR-017**: Runtime data (tokens, cached inputs, answers, and mappings) MUST live in the gitignored `aoc-data/` folder, and the feature MUST NOT write tokens, puzzle text, puzzle inputs, or `.env` files anywhere that version control would pick up.
- **FR-018**: The upstream puzzle library MUST be extended through configuration and wrapping only, never modified, and its own default-user behaviour MUST NOT be reachable through this feature.
- **FR-019**: All behaviour of this feature MUST be verifiable without network access; verification against the real Advent of Code site is a separate, manual, owner-run step with the owner's own account.
- **FR-020**: Whenever a token is successfully verified, the system MUST record, for that user, the sign-in provider (GitHub, Google, Twitter, or Reddit, or "unknown" if it cannot be determined), the Advent of Code account name (or "unknown"), and the account id, obtained from the same lookup used for verification (no extra request). These details MUST be shown when listing users, MUST be updated when a later verification of the same account shows a changed account name, MUST be kept only in the local `aoc-data/` folder, and MUST NOT include the token. An unverified user is shown as "not yet verified".
- **FR-021**: In the default mode the refresh MUST NOT start the browser under any automation control (no automation flags), MUST create the temporary profile owner-only, MUST pick up the session cookie as soon as it is available without waiting for the window to be closed (reading a private, temporary copy of the profile's cookie files, since the live file is locked while the browser runs), and MUST support signing in with any provider that Advent of Code offers.

### Key Entities

- **User**: A local, named identity for one Advent of Code account. Attributes: unique short name, a session token (secret), and the Advent of Code account identity the token belongs to (sign-in provider, account name, and account id, recorded the first time a token for that user is successfully verified, shown when listing users, and compared against on every later refresh). Owns a private data area.
- **Token store**: The single private file holding every user's name and token. Properties: owner-only access, all-or-nothing updates, never committed.
- **User data area**: The per-account folder inside `aoc-data/` holding that account's cached puzzle inputs, answers, and submission results, named by the Advent of Code account identity so it stays stable when the token changes.
- **Refresh session**: One explicit, interactive attempt to obtain a new token for a named user, with a bounded wait, a temporary browser profile, and guaranteed cleanup or reporting. It runs in the default plain-browser mode or, by explicit choice, in the automated-browser mode.
- **Account identity**: The stable account id Advent of Code assigns to an account, together with its sign-in provider and account name, used to confirm a refreshed token belongs to the same person, to show the owner which account stands behind each local name, and to name the data area (by id only).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With two or more registered users, 100% of requests for a given puzzle store and return that user's own input, and a check of every stored file finds zero cases of one user's data appearing under another user's area.
- **SC-002**: In a full automated run of the feature's scenarios, zero full tokens appear in any captured log line, error message, printed output, or debug representation, including messages from the upstream library.
- **SC-003**: 100% of calls that omit the user name fail with an explicit error, and none of them reaches Advent of Code or reads any cached data.
- **SC-004**: An owner with an expired token can restore access for that user in one explicit refresh, signing in once, in under five minutes, without editing any file by hand.
- **SC-005**: In 100% of refresh outcomes (success, timeout, refusal, error), the browser is closed or the owner has been asked to close it, and the temporary profile is removed; where the browser is still running after the bounded wait, the profile is kept owner-only and its path is reported.
- **SC-006**: Replacing or removing one user leaves every other user's token and cached data byte-for-byte unchanged in 100% of tested cases.
- **SC-007**: The token file is created and kept readable only by its owner in 100% of tested cases, and neither an interrupted update nor two simultaneous updates ever leave it unreadable or with entries lost.
- **SC-008**: The complete automated verification for this feature runs without any network access and with overall test coverage of the project at or above 90%.
- **SC-009**: For 100% of verified users, listing users shows the sign-in provider, account name, and account id next to the local name, shows "not yet verified" for the rest, and never shows a token.

## Assumptions

- The owner runs the workspace on their own machine, and the operating-system account is trusted; protection against other local administrators is out of scope.
- Advent of Code identifies an account by a stable account identifier that survives token renewal, and the owner's token is the `session` cookie issued after signing in through GitHub, Google, Twitter, or Reddit.
- Names are used exactly as entered and are never converted or normalised; the allowed form (lower case only) is described in FR-004.
- Looking up the account identity for a token needs one request to Advent of Code per new token; the result (sign-in provider, account name, and account id) is remembered locally so later operations do not repeat it. The account name and provider are personal information: they are shown only to the local owner, kept only under `aoc-data/`, and never committed.
- The default sign-in wait is five minutes and is configurable by the caller.
- A real browser must be installed and a display available for the refresh; where either is missing, the refresh explains this and the owner can retry from a suitable session.
- Verification against the real Advent of Code site is performed manually by the owner with their own account and is never part of automated runs.
- Google refuses to sign in from a browser that identifies as automated, and the tool does not disguise automation. The default refresh mode therefore uses an ordinary, non-automated browser window with a temporary profile, which works with every provider (issue #2); the automated browser remains an explicit opt-in that supports GitHub, Reddit, and Twitter/X. In the default mode the tool reads one cookie (`session`) from a profile it created and deletes; it never reads the owner's own browser profile.
- Caching of fetched pages beyond what the upstream library already stores (feature 002) and submission, throttling, and site-interaction logic (feature 003) build on this feature but are not part of it.
