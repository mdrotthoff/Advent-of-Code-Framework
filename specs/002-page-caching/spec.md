# Feature Specification: Page Caching

**Feature Branch**: `002-000-page-caching`

**Created**: 2026-11-08

**Status**: Implemented (merged as merge request !13, `1a6aac6`)

> **Note (feature 005).** The package was renamed `aoc_framework` by feature 005 (it was `framework`); this text keeps the old name as history.

**Input**: User description: "Feature 002: page caching for Advent of Code puzzle data. Each account's private cache is split by year; the only data shared between users is the initial puzzle page and the example data derived from puzzle pages; nothing else is ever read from another account's folder; nothing expires automatically; an explicit refresh exists for shared items; a user whose token is replaced by one of a different account simply uses the new account's folder; existing flat files from feature 001 are ignored."

## Clarifications

### Session 2026-11-08

- Q: The initial puzzle page that the site sends to a signed-in account also contains parts that belong to that account alone (typically its display name in the page header). What is kept in the shared copy of the initial page? → A: Only the puzzle's own text. The page header and footer, and anything else that belongs to the fetching account, are dropped before the page is stored for everyone, so the shared copy holds nothing about any account.
- Q: When shared example data already exists for a puzzle and a later page provides data for a part that is not stored yet, what happens? → A: Example data is kept per part. A later page may add a part that is missing (for example part two, which appears only after part one is solved) and never replaces a part that is already stored; only an explicit refresh replaces stored data.
- Q: How does an account whose part one was solved on the website get its part-two examples shared? → A: Explicit refresh of the examples first requests the current page, so a newly solved page is saved; reading the account's answer does the same through the upstream library. No page is fetched automatically.
- Q: What standard applies to cached puzzle pages? → A: They remain valid HTML; cleaning serialises parsed markup, and pages saved as received are never altered.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Each account's cached puzzle data is organised by year (Priority: P1)

The workspace owner solves puzzles for one or more Advent of Code accounts. Everything cached for an account (the puzzle input, the saved answers, the record of the last answer submission, and the copies of the puzzle page that were saved after solving a part) is stored in a folder for that account and that puzzle year. After many years of puzzles, no single folder holds an unmanageable number of files, and the owner can find any puzzle's files at a predictable place.

**Why this priority**: This is the reason for the feature. The flat per-account folder from feature 001 grows to roughly 1800 files over twelve years and becomes hard to browse, back up, or clean. Everything else in this feature builds on the new layout.

**Independent Test**: With a fake Advent of Code site, fetch puzzle inputs for several days in two different years for one account and inspect the folders: every file sits in that account's folder for its year, with a name that starts with the year and day, and nothing sits directly in the account folder.

**Acceptance Scenarios**:

1. **Given** a user whose account is recorded, **When** a puzzle input is fetched for year 2025 day 1, **Then** the input is stored in that account's folder for 2025, in a file named for the year and day, and nothing is written directly in the account folder or anywhere else.
2. **Given** the same account, **When** answers are saved and a puzzle page is saved after solving part one or part two, **Then** those files are stored in the same year folder, next to the input for that day.
3. **Given** puzzles from two different years for one account, **When** the folders are listed, **Then** each year has its own folder and no year folder contains files of another year.
4. **Given** a user whose token is replaced by a token of a different account (explicitly allowed), **When** a puzzle is requested again, **Then** the new account's folder is used, the previous account's folder is left exactly as it was, and no file is moved, copied, or deleted.
5. **Given** a user for whom a puzzle was requested through the previous flat layout of feature 001, **When** the same puzzle is requested now, **Then** the old flat files are ignored (not read, moved, or deleted) and the data is fetched into the new layout.
6. **Given** a user whose account has not been recorded yet, **When** the first puzzle is requested, **Then** the account is verified and recorded as before, and the data is stored in the new layout.
7. **Given** a request with a year or day outside the valid range, **When** the puzzle is built, **Then** it fails with a clear message before any file or folder is created.

---

### User Story 2 - One account never sees another account's answers or inputs (Priority: P1)

Several accounts share the workspace. Anything that belongs to a single account (its puzzle input, its answers, the pages that were saved after it solved a part) must never be read for another account, even when the other account asks for the very same puzzle, and even by the upstream puzzle library's own convenience lookups across accounts.

**Why this priority**: A solved-puzzle page contains the account's own answers, and an input is different for every account. Sharing either would reveal another account's answers and make the accounts' data untrustworthy. This is a privacy rule, equal in priority to the layout.

**Independent Test**: Cache a solved page and an input for account B that contain recognisable text. Request the same puzzle for account A through a fake site that serves different content, and confirm A receives only its own data and that none of B's text reaches A's results or example parsing.

**Acceptance Scenarios**:

1. **Given** account B has cached a solved page for a puzzle, **When** account A requests the page for the same puzzle, **Then** A is served from A's own folder or from the site, never from B's folder.
2. **Given** account B has cached a real input, **When** A asks for example data, **Then** B's input is not read and is not given to any example parser.
3. **Given** two accounts, **When** all their files for several puzzles are compared, **Then** each file is read only for the account whose folder holds it.
4. **Given** the upstream library's cross-account lookups, **When** they run, **Then** they find nothing to read, and a guard test fails if a future upstream change makes them reach another account's files.

---

### User Story 3 - The initial puzzle page and the example data are shared (Priority: P2)

The initial puzzle page (the page before any part is solved) is the same for every account, and so is the example data given in the puzzle text. After one account has fetched them, every other account reuses the saved copy and no further request is made for them.

**Why this priority**: It saves requests to the Advent of Code site, which asks automated clients to be considerate, and it makes example data available to every account without each one fetching and parsing the same text. It matters less than the layout and the privacy rule, which it must not weaken.

**Independent Test**: With a fake site that counts requests, have account A fetch a puzzle's initial page and example data, then have account B ask for the same; confirm the site saw no second request for them and that B received identical data.

**Acceptance Scenarios**:

1. **Given** an initial puzzle page that was fetched for one account, **When** another account needs the same page, **Then** the saved copy is used and no new request is made.
2. **Given** a puzzle whose example data was extracted from a page, **When** any account asks for the examples of that puzzle, **Then** the same example data is returned from the shared store.
3. **Given** a solved page that contains an account's own answers, **When** example data is extracted from it, **Then** the shared example file contains only the example inputs and the expected example answers, with no page text, no real input, no answer or display name of any account, and no token.
4. **Given** example data for part two, which appears only after part one is solved, **When** it is extracted from the solving account's page, **Then** only the extracted example data is saved for everyone, never the page.
5. **Given** a shared example file that is damaged or incomplete, **When** it is read, **Then** it is treated as missing and rebuilt, and a partial file is never trusted.
6. **Given** an initial page fetched for an account whose page header shows that account's display name, **When** the page is stored for everyone, **Then** the shared copy contains the puzzle text only and no part of the header or footer.
7. **Given** shared example data that holds part one only, **When** an account that has solved part one has its solved page saved (when it reads its answer, or when the examples are explicitly refreshed) and its examples are then requested, **Then** part two is added and the stored part one is unchanged.
8. **Given** a shared initial page, **When** it is opened in a browser or read by a strict HTML parser, **Then** it is a valid document with the puzzle text intact.

---

### User Story 4 - Cleaning up and refreshing (Priority: P3)

The owner can remove an account's cached data completely without touching anyone else's data or the shared items, and can explicitly refresh a shared item (the initial page or the example data) when it is believed to be out of date. Nothing expires or refreshes on its own.

**Why this priority**: These are housekeeping needs that only matter once the cache has grown; the cache works without them.

**Independent Test**: Cache data for two accounts and the shared items, remove one user with its data, and confirm that only that account's folder is gone; then refresh one shared item and confirm it is fetched again while everything else is unchanged.

**Acceptance Scenarios**:

1. **Given** an account with data in several year folders, **When** its user is removed together with its data, **Then** all of that account's year folders are removed, and other accounts' folders and the shared items remain.
2. **Given** a user removed without removing the data, **When** the folders are inspected, **Then** the account's data is still there for a later user of the same account.
3. **Given** a shared item (initial page or example data) the owner believes is out of date, **When** an explicit refresh is requested, **Then** the item is fetched or rebuilt once and replaced, and no other item changes.
4. **Given** time passing, **When** no refresh is requested, **Then** no cached item expires, is refreshed, or is removed on its own.

---

### Edge Cases

- A shared example file already exists and a later extraction yields different data for a part that is already stored: the stored part is kept unless an explicit refresh is requested; a part that is not stored yet is added.
- Two processes save the same shared item at the same moment: each writes the whole file at once, so the result is one complete file and never a mixture.
- A cached input or saved page is empty or damaged: it is treated as missing and fetched again; an unreadable file never stops other puzzles.
- The page contains no recognisable example data: nothing is saved to the shared store, and the next request tries again.
- A year before the first Advent of Code (2015) or a day outside 1 to 25, or a non-integer value: rejected with a clear message before anything is created.
- The folders cannot be created (permissions, full disk): the operation fails with a clear message and nothing partial is left behind.
- A token appears in any text to be saved (for example in an error page): no token or session value is ever written to the cache or used in a file or folder name.
- Files written by feature 001 in the account's top-level folder remain untouched; the owner may delete them.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Everything cached for one account MUST live in a folder for that account and that puzzle year, named by the account id and the year, with each file named by the year and day as the upstream library names it.
- **FR-002**: The items stored per account and year MUST be the puzzle input, the saved answers for each part, the record of the last answer submission, and the copies of the puzzle page saved after solving part one and part two.
- **FR-003**: Nothing cached for an account MUST be written directly in the account's top-level folder or outside its year folders.
- **FR-004**: The initial puzzle page MUST be stored once, in a shared folder split by year, and used for every account. The shared copy MUST hold only the puzzle's own text: the page header and footer and anything else that belongs to the account that fetched it (such as its display name) MUST be dropped before the page is stored.
- **FR-005**: The example data of a puzzle MUST be stored once, in a separate shared folder split by year, and used for every account. It MUST be kept per part: a part that is not stored yet MAY be added from a later page, and a stored part MUST NOT be replaced except by an explicit refresh.
- **FR-006**: A shared example file MUST contain only the example inputs and the expected example answers per part; it MUST NOT contain page text, any real puzzle input, any account's answer, the account id, any account's display name, or a token.
- **FR-007**: Example data for part two MUST be extracted from the solving account's saved page, and only the extracted example data, never the page, MUST be shared.
- **FR-008**: Nothing in one account's folders MUST ever be read for another account, including the upstream library's lookups of other accounts' saved pages and real inputs; these lookups MUST find nothing to read, and a guard test MUST fail if that stops being true.
- **FR-009**: No cached item MUST expire, refresh, or be removed automatically.
- **FR-010**: The owner MUST be able to explicitly refresh a shared item (the initial page or the example data), which replaces only that item.
- **FR-011**: Items that change over time (statistics, leaderboards, and similar pages) MUST NOT be cached.
- **FR-012**: When a user's token is replaced by a token of a different account, the data MUST follow the account id: the new account's folders are used and the previous account's folders MUST be left untouched.
- **FR-013**: Building a puzzle for a user (by year and day) MUST keep the same signature, account lookup, token verification, dead-token handling, and errors as in feature 001; only where the files are stored changes.
- **FR-014**: Files left in the old flat layout of feature 001 MUST be ignored, never read, moved, or deleted, and no migration MUST be performed.
- **FR-015**: Cache folders MUST be created readable only by their owner and cache files MUST be written readable only by their owner; every write MUST be all-or-nothing so that a crash or a simultaneous write never leaves a partial file.
- **FR-016**: A damaged, empty, or unreadable cached item MUST be treated as missing, with a clear message in the log, and MUST NOT be trusted or stop other puzzles.
- **FR-017**: Year and day MUST be validated (year 2015 or later, day 1 to 25) before any file or folder is created.
- **FR-018**: No token, session value, or cookie MUST be stored in any cached file or used in any cache file or folder name.
- **FR-019**: Removing a user together with its data MUST remove all of that account's year folders and MUST leave other accounts' folders and the shared items untouched; removing a user without its data MUST leave the data in place.
- **FR-020**: All behaviour of this feature MUST be verifiable without network access; request rate limiting, request headers, and answer submission remain out of scope (feature 003).
- **FR-021**: Every cached puzzle page MUST remain valid HTML. Pages saved as received MUST be stored unchanged; the shared initial page MUST be a complete, well-formed HTML document (document type, `html`, `head` with a character set and a title, and `body`), produced by serialising the parsed page and never by cutting text, so no tag is left unclosed or orphaned.

### Key Entities

- **Account cache**: All data cached for one Advent of Code account, private to it, organised in one folder per puzzle year.
- **Puzzle file**: One item of a puzzle day in an account's year folder: the input, an answer, the last submission record, or a saved solved page.
- **Shared initial page**: The puzzle's own text as first shown, before any part is solved, without the page header, footer, or anything else that belongs to an account; identical for every account and stored once per puzzle.
- **Shared example data**: The example inputs and expected example answers of a puzzle, extracted from its page; identical for every account and stored once per puzzle.
- **Cache layout**: The fixed arrangement of private year folders per account and shared folders per year, from which every path is derived.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After caching all days of two puzzle years for one account, no folder holds more than 150 puzzle files and no puzzle file sits in the account's top-level folder.
- **SC-002**: In 100% of tested scenarios with two accounts, no file from one account's folders is read for the other account, including through the upstream library's own lookups.
- **SC-003**: When a second account asks for an initial page or example data that is already cached, zero additional requests for them reach the site.
- **SC-004**: In tests built from pages that contain each account's answers and inputs, zero occurrences of any account's answer, real input, id, or display name appear in any shared file.
- **SC-005**: Zero tokens, cookies, or session values appear in any cache file or file name in all tested scenarios.
- **SC-006**: Given an account id, year, and day, the owner can name the folder and the file names of that puzzle's files without searching (`<account id>/<year>/<year>_<DD>_...`), and every path used by the feature follows that rule in 100% of tested cases.
- **SC-007**: The complete automated verification runs without network access with project coverage at or above 90%.
- **SC-008**: In 100% of tested cases every page this feature writes or rewrites, including each shared initial page after cleaning and after a refresh, passes a strict well-formedness check (one document, balanced and properly nested elements, quoted attributes), and every page saved as received is byte-identical to what the site sent.

## Assumptions

- Feature 001 (multi-user support) provides the account id and the named users; this feature changes where their puzzle data is stored, not who the users are.
- Advent of Code years start in 2015 and each year has at most 25 days; whether a given day has been released is decided by the site, not by the cache.
- The shared example data is the same for every account, so what is stored for a part is kept; a different later extraction does not replace it unless an explicit refresh is requested, while parts that are not stored yet can still be added.
- Part-two example data is only available from a page saved after solving part one, and only its extracted example data is shared. That page is saved when the account reads its answer for the solved part or explicitly refreshes the examples.
- Nothing expires automatically because inputs and answers do not change for an account and the site rarely edits a puzzle page; the owner refreshes a shared item explicitly when needed.
- No migration is needed because the only data in the old flat layout comes from acceptance testing and can be deleted by the owner.
- The shared folders are split by year, like the private folders, for the same manageability reason.
- Throttling, request headers, and answer submission (feature 003) are separate and unchanged by this feature.
- The data lives in the gitignored runtime data folder; puzzle text and inputs are never committed or redistributed (project rule).
