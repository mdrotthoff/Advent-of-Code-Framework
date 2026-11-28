# Feature Specification: Account Identity and Sign-In

**Feature Branch**: `004-000-account-identity`

**Created**: 2026-11-23

**Status**: Implemented (merged as merge request !19, `9cf4072`)

> **Note (feature 005).** The package was renamed `aoc_framework` by feature 005 (it was `framework`); this text keeps the old name as history.

**Input**: User description: "Feature 004: account identity and sign-in (package `framework.users`, extending feature 001; aocd reached only through the existing gateway). \"Multi-user\" means several Advent of Code accounts held by one owner, not several people: a local name is a handle for an account. A local name is always derived from the account, as `<provider>-<account name>` (for example `github-mdrotthoff`, `reddit-drotthoff`, `google-david-rotthoff`): provider is one of github, google, twitter, reddit; the account name is folded to ASCII, lower-cased, every run of characters other than a-z and 0-9 becomes one hyphen, hyphens at the ends are removed, an empty result becomes `account`; the whole name is cut to 32 characters (the allowed-name rule of feature 001 is unchanged, so existing files stay readable); when a different account already holds the derived name a short suffix from the account id is added within the 32 characters; a provider that cannot be determined gives an error naming the fix, never a made-up name. Names are stable: if the provider later renames the account, the name does not change by itself; listing marks a name that no longer matches its account, and an explicit `align_user_name(name=)` renames the entry to the current derived name (token and account entries move together under the shared lock, the per-account wait limit is carried, cached data is untouched because it is keyed by account id). No free-form aliases. Accounts are created only after verification: `sign_in()` opens the ordinary browser window (as `refresh_token` does), verifies the session cookie with Advent of Code, derives the name, and stores token and account together; an account that is already registered gets its token replaced under its existing name; `enter_token()` (manual token entry, for machines with no display or no Firefox) does the same from a hidden prompt: interactive terminal only, the token is never an argument, an environment value, a log line or output, and it is verified before anything is stored. `refresh_token(name=)` is unchanged for an existing account. Adding a name first and an unverified token store are removed from the public API (`add_user`, `replace_token`); an existing entry with no verified account is listed as \"needs sign-in\", can be removed, and is never deleted silently. Rules that stay: every operation names its user; no default or ambient user; an account is held by only one local name; a token or account held by another name is refused; tokens appear only masked (at most the last four characters); sign-in and token entry are explicit and interactive and never run from tests, CI or background code; no network and no browser in automated verification; owner-only modes (0700/0600), atomic writes and the exclusive lock as in features 001 to 003; keyword-only parameters; the cache layout of feature 002 and the site rules of feature 003 unchanged. This feature supersedes, and the feature 001 spec notes as superseded, the rule that adding or replacing a token never contacts Advent of Code, the add-name-then-sign-in order, and the wording of \"users\" for people. Out of scope: renaming the public identifiers `user`/`AocUser` to `account`, a GUI, a command-line front end, solution scaffolding, caching pages. Acceptance (owner, later, PowerShell 7 commands): sign-in with each provider the owner holds creates the derived name; closing the window before signing in stores nothing; the temporary profile is removed; signing in again with the same account replaces the token under the same name; token entry; migration of `uat-a` and `uat-b` with `align_user_name`; no token appears in output, history or project files."

## Clarifications

### Session 2026-11-23

- Q: When a sign-in or token entry produces a token that an old, never-verified entry already holds, what should happen? → A: The old entry is adopted: it is renamed to the derived name and the verified account is recorded for it, in one step under the shared lock; nothing is deleted. If the account is already registered under a different name, the token and the account are held by two different entries and the operation is refused with nothing stored.
- Q: When the derived name is already used by an entry that is not a different verified account, what should happen? → A: Refuse until the owner removes it: for a never-verified entry with a different token the operation stores nothing and the error names the entry and the fix; for the same account's own entry an align is a no-op that says the name already matches. Nothing is overwritten and the suffix rule is not used for this case.
- Q: Because the token file and the account file cannot be changed in one atomic step, what should a rename or creation guarantee if the program stops between the two writes? → A: Remove the problem: tokens, account details and each account's wait limit are kept in one combined private file, so one atomic write changes an entry completely and there is no half-done state between two files.
- Q: How should the existing token file and account file become the combined file? → A: Automatically at the first read: under the shared lock the combined file is created from both old files and checked; the old files are left untouched as a backup and never deleted, and afterwards only the combined file is used. A damaged old file stops the migration and every operation as in feature 001 (nothing is created or repaired); if the lock cannot be taken in time the read uses the old files as they are and the migration is tried again at the next read.

## Terms

- **Account**: one Advent of Code account, identified by its account id and shown as a sign-in provider (github, google, twitter, reddit) plus an account name. One owner may hold several (for example one through GitHub, one through Google, one through Reddit). "Multi-user" in this project means several accounts held by one owner, not several people.
- **Local name** (also "user name" in feature 001 and in the public identifiers `user` and `AocUser`): the short handle by which the owner names an account in every operation. It is a handle for an account, not for a person.
- **Identifiers**: the public identifiers keep the word "user" (`get_user`, `list_users`, `AocUser`); text for the owner says "account" or "local name". This is deliberate (renaming is out of scope) and not a contradiction.
- **Derived name**: the local name this feature computes from an account, `<provider>-<account name>` in the form described in FR-002 to FR-006.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an account by signing in (Priority: P1)

The owner starts a sign-in without typing any name. An ordinary browser window opens at the Advent of Code login page, the owner signs in with whichever provider holds the account, and the session is verified with Advent of Code. Only then is the account created, under a local name derived from the provider and the account name (for example `github-mdrotthoff`), with its token and account details stored together. Signing in again with an account that is already registered replaces that account's token under its existing name.

**Why this priority**: Today the owner must invent a name before anything is known about the account, so names can say the opposite of the account they hold. Creating the account only after verification, under a name that matches it, is the core of the feature and the minimum useful slice.

**Independent Test**: With a stand-in for the browser and a made-up owner lookup, sign in as accounts at each provider and confirm each is created under its derived name with its details recorded and no unverified entry left behind; sign in again with the same account and confirm the token is replaced under the same name and nothing else changes.

**Acceptance Scenarios**:

1. **Given** no accounts, **When** the owner signs in with a GitHub account named `mdrotthoff`, **Then** one account is created under the local name `github-mdrotthoff`, its token and details (provider, account name, account id) are stored together, and the confirmation names the local name and shows no token.
2. **Given** a Google account whose display name is `David Rotthoff`, **When** the owner signs in with it, **Then** it is created under `google-david-rotthoff`.
3. **Given** an account already registered under a local name, **When** the owner signs in with that same account again, **Then** its token is replaced under the existing local name and no second entry is created, even if the existing name differs from the derived name.
4. **Given** two different accounts whose derived names would be identical, **When** the second is signed in, **Then** it is created under the derived name plus a short suffix taken from its account id, within the 32-character limit, and the first account's name is unchanged.
5. **Given** a sign-in whose provider cannot be determined, **When** the session has been verified, **Then** nothing is stored and the error explains the problem and the fix; no name is invented.
6. **Given** the owner closes the window before signing in, or does not sign in within the time allowed, **When** the sign-in ends, **Then** it stops with a clear message, nothing is stored, and the temporary profile is removed or reported as in feature 001.
7. **Given** a sign-in whose token is already held by a different local name that has a verified account, or whose account is already registered under a different name from the one holding the token, **When** the account is verified, **Then** the sign-in is refused and nothing is stored, as in feature 001.
   7a. **Given** a never-verified entry that holds a token and a verified account that is not registered under any name, **When** a sign-in or token entry produces that same token, **Then** that entry is adopted: it is renamed to the derived name and the verified account is recorded for it, in one atomic write under the shared lock, and no entry is deleted.
8. **Given** a run without an interactive terminal or without a display (tests, CI, background code), **When** a sign-in is requested, **Then** it fails with an explanatory error and opens nothing.
9. **Given** any operation other than an explicit sign-in or refresh, **When** a token is missing or expired, **Then** no browser is ever opened.

---

### User Story 2 - Keep names matching their accounts, including the existing ones (Priority: P2)

The owner already has accounts registered under names that were chosen freely (for example `uat-a` for a GitHub account and `uat-b` for a Reddit account). Listing the accounts shows which names do not match their account. An explicit, named request renames an entry to its current derived name, moving the token and the account details together and keeping the per-account wait limit, while the cached puzzle data stays where it is. Entries that were never verified are shown as needing sign-in and can be removed.

**Why this priority**: The existing accounts must be brought in line, and a provider may rename an account later. It builds on User Story 1 (the derived name) but is useful on its own.

**Independent Test**: In an isolated data folder with entries `uat-a` (verified GitHub account) and `uat-b` (verified Reddit account), first read the accounts from the two old files and see the combined file created with both entries and the old files unchanged; list the accounts and see both marked as not matching; rename each and confirm the new names, the unchanged cached data, the unchanged wait limit, and that the old names are gone.

**Acceptance Scenarios**:

1. **Given** a verified account whose local name differs from its derived name, **When** the owner lists accounts, **Then** the entry is shown with its provider, account name and account id and is marked as not matching.
2. **Given** such an entry, **When** the owner asks to align its name, **Then** the whole entry (token, account details and wait limit) moves to the derived name in one atomic write, the cached data is untouched, and the old name no longer exists.
3. **Given** an entry whose name already equals the derived name, **When** the owner asks to align it, **Then** nothing changes and the owner is told it already matches.
4. **Given** the provider renames the account, **When** the next verification records the new account name, **Then** the local name does not change by itself and listing marks the mismatch.
5. **Given** the derived name is held by a different account, **When** the owner aligns an entry, **Then** the derived name carries the account-id suffix as in User Story 1 and nothing of the other account is touched.
6. **Given** an entry whose account was never verified, **When** the owner lists accounts, **Then** it is shown as needing sign-in, an attempt to align it explains that a sign-in is required first, and it can be removed; it is never deleted silently.
7. **Given** an unknown local name, **When** an align is requested, **Then** it is refused with the list of known names and nothing changes.
8. **Given** two programs changing the combined file at the same moment, **When** an entry is renamed, **Then** the shared lock keeps the file consistent, and if the lock is not available in time the rename fails with a clear message and changes nothing.
9. **Given** the token file and the account file of feature 001 and no combined file, **When** the stored accounts are first read, **Then** the combined file is created holding every name, token, account detail and wait limit, the two old files are unchanged and kept, and later reads use only the combined file.
10. **Given** the same starting point, **When** an old file is damaged, **Then** nothing is created and the operation stops with the damaged-file message; **and when** the lock is not free in time, **Then** the read uses the old files as they are and the migration is tried again at the next read.

---

### User Story 3 - Enter a token by hand when no browser is available (Priority: P3)

On a machine with no display or no Firefox, the owner pastes the session token into a hidden prompt in an interactive terminal. The token is verified with Advent of Code before anything is stored, and the account is then created or its token replaced exactly as for a sign-in, under the derived name.

**Why this priority**: A fallback for machines where the browser sign-in cannot run; the sign-in now works with every provider, so this is needed less often, but it keeps the project usable on a plain terminal.

**Independent Test**: With a fake hidden prompt and a made-up owner lookup, enter a token and confirm the account is created under its derived name; enter a dead or foreign token and confirm nothing is stored; confirm the token appears nowhere in output, logs or arguments.

**Acceptance Scenarios**:

1. **Given** an interactive terminal, **When** the owner enters a live token for a new account, **Then** the account is created under its derived name, and only the provider, account name and local name are shown.
2. **Given** a live token for an account that is already registered, **When** it is entered, **Then** the token is replaced under the existing name.
3. **Given** a token that is dead or that Advent of Code cannot verify, **When** it is entered, **Then** nothing is stored and the message says so without showing the token.
4. **Given** a token already held by a different local name, **When** it is entered, **Then** it is refused and nothing is stored.
5. **Given** no interactive terminal, **When** token entry is requested, **Then** it fails with an explanatory error before reading anything.
6. **Given** any token entry, **When** it succeeds or fails, **Then** the token never appears as a function argument, a command-line or environment value, a log line, an error message or printed output.

---

### Edge Cases

- A name derived from an account name made only of symbols or of non-Latin characters folds to an empty result and becomes `account` (so the derived name is `<provider>-account`); because that name is generic, the account-id suffix is always added to it.
- The account name is `unknown` (the site did not reveal it) but the provider and account id are known: it is treated like an empty result (`account` plus the id suffix); the name is never `<provider>-unknown`.
- The provider is `unknown` or not one of github, google, twitter, reddit: no name is derived, the operation stores nothing, and the message names the fix (retry, or sign in with a supported provider).
- A very long account name: the derived name is cut to 32 characters with any trailing hyphen removed; if the cut name is held by a different account, the suffix is added and the name is cut further so that the whole name still fits in 32 characters.
- The derived name is used by a never-verified entry with a different token: the operation stores nothing and the error names the entry and the fix (remove it); the suffix is not used and the entry is not overwritten (FR-005a).
- The suffix itself collides (another account with the same last digits): more digits of the account id are used until the name is unique; the account id is unique, so this always ends.
- Two accounts at different providers with the same account name: the provider prefix keeps their names different.
- An entry registered under a legacy name such as `uat-a` keeps working under that name until the owner aligns it; every operation still names it exactly.
- An entry with no verified account: shown as needing sign-in, can be removed, cannot be aligned, and is never removed or rewritten automatically.
- The combined file (or, before the migration, either old file) is damaged: the damaged-file rules of feature 001 apply, nothing is repaired or replaced automatically, every operation stops with a message that does not show contents, and the migration creates nothing. An old file that is missing means no entries from it.
- A rename or creation is interrupted: the combined file is replaced by one atomic write, so after a restart the entry exists completely under its old name or completely under its new name, never in between, and never with its token and its account details apart.
- The owner signs in with an account whose token is held under a legacy name: the token is replaced under that legacy name (no automatic rename), and listing marks the mismatch.
- A never-verified entry holds the token that a sign-in has just verified: the entry is adopted and renamed to the derived name (FR-011); if that account is already registered under another name, the sign-in is refused and the owner is told which two entries conflict.
- The prompt for token entry receives an empty value or only whitespace: nothing is stored and the owner is told no token was entered.
- Advent of Code cannot be reached while verifying: nothing is stored, and the message says the account could not be verified.
- A token pasted with surrounding whitespace or a trailing newline: the whitespace is removed before verification and never stored.

## Requirements *(mandatory)*

### Functional Requirements

**Names that match accounts**

- **FR-001**: The system MUST treat a local name as a handle for exactly one Advent of Code account, and MUST describe the project's "multi-user" capability as several accounts held by one owner.
- **FR-002**: The system MUST derive an account's local name as the sign-in provider (one of `github`, `google`, `twitter`, `reddit`), a hyphen, and a form of the account name.
- **FR-003**: The form of the account name MUST be built by folding the name to ASCII letters and digits, converting to lower case, replacing every run of characters other than `a` to `z` and `0` to `9` with a single hyphen, and removing hyphens at either end; an empty result MUST become `account`.
- **FR-004**: The derived name MUST never exceed 32 characters, MUST match the allowed-name rule of feature 001 (which is unchanged), and MUST NOT end in a hyphen; a longer result is cut to fit.
- **FR-005**: When a different account already holds the derived name, the system MUST add a short suffix made from the end of the account id (a hyphen and the last four digits, or all digits if there are fewer), using more digits when needed until the name is unique, while keeping the whole name within 32 characters; an account name that folded to `account` always receives the suffix.
- **FR-005a**: When the derived name is already used by a never-verified entry that does not hold the token being verified, the system MUST store nothing and fail with an error that names that entry and the fix (remove it, or sign in to it); the suffix rule of FR-005 applies only when a *different verified account* holds the name.
- **FR-006**: When the provider is unknown or not supported, the system MUST NOT derive a name; the operation MUST store nothing and fail with an error that names the fix.
- **FR-007**: A local name MUST NOT change by itself when the provider later reports a different account name; the system MUST NOT offer free-form aliases, so the only local names created by this feature are derived names.

**Creating accounts only after verification**

- **FR-008**: An account MUST be created only after its token has been verified with Advent of Code; the system MUST NOT create or keep an entry for an unverified token or for a bare name, and the public operations that add a name first (`add_user`) or replace a token without verifying it (`replace_token`) MUST be removed from the public interface.
- **FR-009**: The system MUST provide an explicit sign-in operation that needs no name: it opens an ordinary browser window as the existing refresh does (same bounded wait, same temporary private profile, same cleanup and reporting), verifies the session cookie, derives the name, and stores the token and the account details together in one step.
- **FR-010**: When the verified account is already registered, the sign-in MUST replace that entry's token under its existing local name, MUST create no second entry, and MUST NOT rename it.
- **FR-011**: The system MUST keep the rule that an account is held by only one local name and that a token or an account held by a different name is refused, with nothing stored. The one exception is a never-verified entry that holds the very token being verified, provided the verified account is not registered under any name: that entry is adopted (renamed to the derived name, with the verified account recorded, in one operation under the shared lock) and nothing is deleted; if the account is registered under a different name, the operation is refused. An empty token is never held by any entry: two entries without a token never conflict, and an empty token never matches a verified token.
- **FR-012**: The existing refresh of a named account (`refresh_token`) MUST keep its behaviour for an existing account, including refusing a token from a different account unless the owner explicitly allows a change. For an entry that was never verified, the refresh verifies the new token and records the account on that entry under its existing name (no rename and no derived name; listing then marks the mismatch).
- **FR-013**: The system MUST provide an explicit manual token entry for machines with no display or no Firefox: it MUST require an interactive terminal, MUST read the token from a hidden prompt, MUST verify it with Advent of Code before storing anything, and MUST then create or update the account exactly as the sign-in does (FR-009 to FR-011).
- **FR-014**: The token MUST NOT be accepted as a function argument, command-line argument or environment value by manual token entry, and MUST NOT appear in output, logs, errors or debug text; surrounding whitespace MUST be removed before verification and never stored; an empty entry MUST store nothing.
- **FR-015**: Sign-in and manual token entry MUST run only when explicitly requested by the owner in an interactive terminal; they MUST fail with an explanatory error from tests, CI and background code, and MUST NOT open a browser or read a prompt in that case.
- **FR-016**: The system MUST keep every account's local name, token, account details (provider, account name, account id) and per-account wait limit together in one combined private file, changed only by one atomic write under the shared exclusive lock, so that an entry can never be left half changed, with its token and its account details apart, by a success, a failure or an interruption.

**Aligning existing names**

- **FR-017**: Listing accounts MUST show each verified account with its local name, provider, account name and account id, MUST mark a local name that differs from its current derived name, MUST show an unverified entry as needing sign-in, and MUST NOT show any token.
- **FR-018**: The system MUST provide an explicit operation, naming one local name, that renames that entry to its current derived name; the whole entry (token, account details and wait limit) MUST move in one atomic write under the shared lock, the per-account wait limit MUST be carried, no cached puzzle data MUST be moved or changed (it is keyed by account id), and the old name MUST no longer exist afterwards.
- **FR-019**: An align request for an entry whose name already equals its derived name MUST change nothing and say so; for an unknown name it MUST fail with the list of known names; for an entry with no verified account it MUST fail and explain that a sign-in is needed first; it MUST apply the collision rule of FR-005 when the derived name is held by a different account.
- **FR-020**: A rename MUST be all-or-nothing; if the shared lock cannot be taken in the time feature 001 allows, or the file is damaged, the operation MUST fail with a clear message and change nothing.
- **FR-021**: An existing entry with no verified account MUST be listed as needing sign-in, MUST be removable by the owner, and MUST NOT be deleted, rewritten or migrated automatically, except that adoption under FR-011 renames such an entry when a verified token identical to its own is supplied by an explicit sign-in or token entry.

**Rules that stay**

- **FR-022**: Every operation that contacts Advent of Code or reads cached data MUST still name its user; the system MUST NOT use a default, remembered or environment-supplied user, and a legacy name MUST keep working exactly as entered until the owner aligns it.
- **FR-023**: Tokens MUST appear only masked (at most the last four characters) in any message; the data folder and the combined file MUST keep the owner-only modes (0700 and 0600) and atomic writes of features 001 to 003; the cache layout of feature 002 and the site rules of feature 003 MUST be unchanged.
- **FR-024**: All behaviour of this feature MUST be verifiable without network access and without a real browser; verification with real accounts is a separate, manual, owner-run step.
- **FR-025**: The feature 001 specification MUST carry a note, with its history kept, that this feature supersedes the storage of tokens and account details in two files, the rule that adding or replacing a token never contacts Advent of Code, the add-a-name-then-sign-in order, and the use of "users" to suggest people.
- **FR-026**: The first read of the stored accounts, when the combined file does not exist yet and at least one old file does, MUST create the combined file from the old token file and account file under the shared lock and check it before use; the old files MUST be left byte-for-byte unchanged, MUST never be deleted by the system, and MUST NOT be used again once the combined file exists; a damaged old file MUST stop the migration and every operation as in feature 001, and if the lock cannot be taken in time the read MUST use the old files as they are and the migration MUST be tried again at the next read.

### Key Entities

- **Account**: An Advent of Code account: account id, sign-in provider, account name; held under exactly one local name.
- **Local name**: The handle for an account. Created by this feature only as a derived name; legacy free-form names remain valid until aligned.
- **Derived name**: Provider, hyphen, and a lower-case ASCII form of the account name, at most 32 characters, with an account-id suffix when needed for uniqueness.
- **Sign-in session**: One explicit, interactive, bounded attempt to obtain and verify a session through the browser window; ends in a stored account or nothing.
- **Token entry**: One explicit, interactive attempt to supply a session token through a hidden prompt; verified before it is stored.
- **Unverified entry**: A leftover entry from feature 001 with a name (and possibly a token) but no verified account; shown as needing sign-in.
- **Combined account file**: The one private file that holds, for every local name, its token, its recorded account details and its per-account wait limit; it replaces the two files of feature 001 (the old files are kept as a backup after the migration).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100% of tested sign-ins and token entries for each of the four providers, the account is created under the derived name (provider, hyphen, folded account name) and the owner types no name.
- **SC-002**: In 100% of tested runs, no account entry exists after a failed, refused, timed-out or cancelled sign-in or token entry; after any success exactly one entry exists, and the stored entry is complete (token and account details together).
- **SC-003**: For a set of made-up account names covering mixed case, spaces, accents, symbols only, empty, `unknown`, and names longer than 32 characters, 100% of derived names match the allowed-name rule, are at most 32 characters, and are unique among different accounts.
- **SC-004**: Signing in again with an already registered account leaves exactly one entry for it, under its original name, with only its token replaced, in 100% of tested cases.
- **SC-005**: After aligning an entry, 100% of the following hold: the new name works for every operation, the old name is refused as unknown, the wait limit is unchanged, and every cached file is byte-for-byte unchanged.
- **SC-006**: In a full automated run of this feature's scenarios, zero full tokens appear in any captured output, log line, error text, argument or debug form, including for manual token entry.
- **SC-007**: An owner holding accounts at three providers can register all of them, in three sign-ins with no names typed, in under five minutes of owner time each, and can bring the two existing accounts `uat-a` and `uat-b` to their derived names with two explicit requests.
- **SC-008**: After the automatic migration to the combined file, 100% of existing entries (names, tokens, account details and wait limits) are present and unchanged in meaning, and both old files are byte-for-byte unchanged and still present.
- **SC-009**: The complete automated verification runs without network access or a real browser, and overall coverage of the project stays at or above 90%.

## Assumptions

- Feature 001's rules for its token and account files (private modes, atomic writes, exclusive lock with a five-second wait, damaged files never repaired automatically) now apply to the one combined file, and feature 001's browser sign-in mechanics (ordinary window, temporary private profile, bounded wait, cleanup and reporting) are reused unchanged; this feature changes who chooses the name and when an account is created, not how files are protected.
- The sign-in providers are those feature 001 supports: github, google, twitter and reddit. An account name is whatever Advent of Code shows (for example a Google display name with spaces); it is not guaranteed to be unique or ASCII.
- The account id is unique and stable and is the true identity of an account; names are conveniences and may drift if an account is renamed at the provider, which is why alignment is explicit and never automatic.
- The public identifiers `user`, `AocUser`, `get_user`, `list_users`, `check_token`, `remove_user` and `refresh_token` keep their names; renaming them to "account" is out of scope here and is left to a later feature.
- Removing `add_user` and `replace_token` from the public interface is accepted because nothing outside this repository calls them; the two functions stay as internal functions of `framework.users.registry`, used by the stores and by tests, and are no longer exported from `framework.users`.
- An account record in the old account file that has no token entry was never listed; it is not carried into the combined file and therefore no longer reserves its account id.
- The unverified entries that exist today are few and owner-managed; they are listed as needing sign-in and the owner removes or replaces them by hand.
- Verification against the real site (signing in with each provider, the migration of `uat-a` and `uat-b`) is manual and owner-run, with the acceptance commands given for PowerShell 7 on Linux.
- A command-line front end, a graphical front end, renaming of the identifiers, solution scaffolding and caching of pages are out of scope.
