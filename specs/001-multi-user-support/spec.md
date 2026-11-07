# Feature Specification: Multi-User Support

**Feature Branch**: `001-000-multi-user-support`

**Created**: 2026-11-07

**Status**: Draft

**Input**: User description: "As the owner of this workspace I want several Advent of Code accounts managed side by side so that puzzle inputs, answers, and submissions for each account stay separate. Users have a short local name. Each user's session token is stored locally and never appears in logs, errors, output, or git. Every operation that talks to Advent of Code or reads cached data names the user explicitly; there is no default or ambient user. Unknown users, missing tokens and expired tokens fail with clear messages that name the fix, and an explicit refresh flow lets the owner gather a new token through an assisted login in a real browser window (the owner signs in themselves and only the session cookie is read) and stores it for the right user only. Adding, listing, replacing, and removing users is possible, and removing a user never deletes another user's data."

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

1. **Given** an empty workspace, **When** the owner adds a user with a valid name and token, **Then** the user appears in the list of users and the token is stored in a file readable only by the owner.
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
4. **Given** the new token belongs to a different Advent of Code account than the user's previous token, **When** the refresh completes, **Then** it is refused and nothing is stored, unless the owner explicitly allowed an account change.
5. **Given** the owner does not sign in within the time allowed, **When** the time runs out, **Then** the refresh stops with a timeout message and stores nothing.
6. **Given** a refresh that succeeds, times out, or fails for any reason, **When** it ends, **Then** the browser window has been closed and its temporary profile discarded.
7. **Given** a run without an interactive terminal or without a display (for example tests, CI, or background code), **When** a refresh is requested, **Then** it fails with an explanatory error instead of opening anything.
8. **Given** any operation other than an explicit refresh request, **When** a token is missing or expired, **Then** no browser is ever opened automatically.

---

### Edge Cases

- The token file does not exist yet, exists but is empty, or contains malformed content: it is treated as "no users" or reported as damaged with a clear message, without leaking contents and without being overwritten silently.
- The token file or its folder is readable by other accounts on the machine: this is detected and reported, or fixed to owner-only access when the file is rewritten.
- Two names differing only by letter case are given: names are case-insensitive for uniqueness, and the stored form is lower case.
- A user is removed while their cached puzzle data exists: the data is kept by default so it is never lost by accident.
- The owner closes the browser window before signing in: the refresh ends promptly with an error and stores nothing.
- The browser opens but the login lands on an Advent of Code account that already has a different local user name: the owner is told which existing name already holds that account, and nothing is stored.
- A token expires between verification and use: the next operation reports the expired token as described above.
- Advent of Code cannot be reached while verifying a new token: the refresh fails with a clear message and stores nothing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let the owner register any number of users, each identified by a short local name, and keep each user's token, cached puzzle inputs, answers, and submission results separate from every other user's.
- **FR-002**: Every operation that contacts Advent of Code or reads a user's cached data MUST require the user to be named; the system MUST NOT fall back to a default user, a remembered user, or a session value supplied through the environment or a standalone token file.
- **FR-003**: A request made for one user MUST NOT send, read, or store any other user's token or data.
- **FR-004**: The system MUST reject unknown user names with a message that lists the known names, and MUST reject invalid names (empty, over 32 characters, or with characters other than lower-case letters, digits, hyphen, and underscore, starting with a letter) before touching any file.
- **FR-005**: Users' tokens MUST be kept in a single private file inside the gitignored `aoc-data/` folder, readable only by the owner, and the folder that holds it MUST also be owner-only.
- **FR-006**: Updates to the token file MUST be all-or-nothing, so a crash or interruption never leaves it partly written, empty, or with another user's entry lost.
- **FR-007**: Tokens MUST never appear in full in logs, error messages, printed output, exception text, debug representations of users, or any file other than the private token file; where a token must be identified it is shown only as a masked short form. This includes messages produced by the upstream puzzle library.
- **FR-008**: The owner MUST be able to add a user, list users (names only), replace a user's token, and remove a user; removing a user MUST NOT delete any other user's token or data, and MUST keep the removed user's cached data unless the owner explicitly requests its deletion.
- **FR-009**: The system MUST refuse to register a token that is already registered under a different name.
- **FR-010**: When a user's token is missing or expired, the operation MUST fail with a distinct, clear error that names the user, states whether the token is missing or expired, and names the refresh step; it MUST NOT prompt, open a browser, or try to recover automatically.
- **FR-011**: The owner MUST be able to explicitly request a token refresh for a named user, which opens a real browser window with a fresh temporary profile at the Advent of Code login page and waits for the owner to sign in.
- **FR-012**: The refresh MUST only be possible in an interactive terminal with a display, and MUST fail with an explanatory error otherwise.
- **FR-013**: The refresh MUST wait a bounded time for the sign-in (default five minutes) and then stop with a timeout message without storing anything.
- **FR-014**: The refresh MUST read only the Advent of Code session cookie, MUST never read, store, or type the owner's sign-in credentials for the identity provider, and MUST never echo or log the token.
- **FR-015**: Before storing a refreshed token, the system MUST verify that it is accepted by Advent of Code and that it belongs to the same Advent of Code account as the user's previous token; a token from a different account MUST be refused unless the owner explicitly allows an account change.
- **FR-016**: The refresh MUST always close the browser and discard its temporary profile, whether it succeeds, times out, is refused, or fails.
- **FR-017**: Runtime data (tokens, cached inputs, answers, and mappings) MUST live in the gitignored `aoc-data/` folder, and the feature MUST NOT write tokens, puzzle text, puzzle inputs, or `.env` files anywhere that version control would pick up.
- **FR-018**: The upstream puzzle library MUST be extended through configuration and wrapping only, never modified, and its own default-user behaviour MUST NOT be reachable through this feature.
- **FR-019**: All behaviour of this feature MUST be verifiable without network access; verification against the real Advent of Code site is a separate, manual, owner-run step with the owner's own account.

### Key Entities

- **User**: A local, named identity for one Advent of Code account. Attributes: unique short name, a session token (secret), and the Advent of Code account identity the token belongs to (learned when the token is first verified). Owns a private data area.
- **Token store**: The single private file holding every user's name and token. Properties: owner-only access, all-or-nothing updates, never committed.
- **User data area**: The per-account folder inside `aoc-data/` holding that account's cached puzzle inputs, answers, and submission results, named by the Advent of Code account identity so it stays stable when the token changes.
- **Refresh session**: One explicit, interactive attempt to obtain a new token for a named user, with a bounded wait, a temporary browser profile, and a guaranteed cleanup.
- **Account identity**: The stable identifier Advent of Code assigns to an account, used to confirm a refreshed token belongs to the same person and to name the data area.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With two or more registered users, 100% of requests for a given puzzle store and return that user's own input, and a check of every stored file finds zero cases of one user's data appearing under another user's area.
- **SC-002**: In a full automated run of the feature's scenarios, zero full tokens appear in any captured log line, error message, printed output, or debug representation, including messages from the upstream library.
- **SC-003**: 100% of calls that omit the user name fail with an explicit error, and none of them reaches Advent of Code or reads any cached data.
- **SC-004**: An owner with an expired token can restore access for that user in one explicit refresh, signing in once, in under five minutes, without editing any file by hand.
- **SC-005**: In 100% of refresh outcomes (success, timeout, refusal, error), the browser is closed and its temporary profile removed.
- **SC-006**: Replacing or removing one user leaves every other user's token and cached data byte-for-byte unchanged in 100% of tested cases.
- **SC-007**: The token file is created and kept readable only by its owner in 100% of tested cases, and an interrupted update never leaves it unreadable or with entries lost.
- **SC-008**: The complete automated verification for this feature runs without any network access and with overall test coverage of the project at or above 90%.

## Assumptions

- The owner runs the workspace on their own machine, and the operating-system account is trusted; protection against other local administrators is out of scope.
- Advent of Code identifies an account by a stable account identifier that survives token renewal, and the owner's token is the `session` cookie issued after signing in through GitHub, Google, Twitter, or Reddit.
- Names are case-insensitive for uniqueness and are stored in lower case; the allowed form is described in FR-004.
- Looking up the account identity for a token needs one request to Advent of Code per new token; the result is remembered locally so later operations do not repeat it.
- The default sign-in wait is five minutes and is configurable by the caller.
- A real browser must be installed and a display available for the refresh; where either is missing, the refresh explains this and the owner can retry from a suitable session.
- Verification against the real Advent of Code site is performed manually by the owner with their own account and is never part of automated runs.
- Caching of fetched pages beyond what the upstream library already stores (feature 002) and submission, throttling, and site-interaction logic (feature 003) build on this feature but are not part of it.
