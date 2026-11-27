# Feature Specification: Site Interaction

**Feature Branch**: `003-000-site-interaction`

**Created**: 2026-11-15

**Status**: Implemented (merged as merge request !17, `539d190`)

> **Note (feature 005).** The package was renamed `aoc_framework` by feature 005 (it was `framework`); this text keeps the old name as history.

**Input**: User description: "Feature 003: site interaction for Advent of Code (package framework.site, extending aocd without modifying it). Every request to adventofcode.com made for any named user identifies itself with a User-Agent made of the project name and version only (no URL, no email; accepted deviation: no contact is given) and is spaced by an in-process minimum gap shared by all users in the process, enforced before every GET and POST, with time injectable so that automated tests never really sleep. A puzzle that has not unlocked yet (midnight America/New_York on its December day) is never requested; the caller gets the remaining time instead. Answer submission is CachedPuzzle.submit_answer(part, value): it returns a typed result (correct, wrong with a too-high or too-low hint, already solved, known from the local result memory without a request, too soon) instead of printing; it never opens a web browser; it uses the existing local result memory (post.json) written atomically and owner-only; on a too-soon reply it waits and retries up to a configurable limit through an injectable sleeper, then raises an error that carries the remaining wait; it never logs or stores a token or the submitted answer outside the existing local memory. Constraints: owner-only data modes (0700/0600) and atomic writes as in feature 002, no network and no real sleeps in automated verification, keyword-only parameters, aocd reached only through the existing gateway and pinned by guard tests, the signature of AocUser.puzzle(year=, day=) and the cache layout of feature 002 unchanged, statistics and other changing pages still never cached. Out of scope: caching changing pages, the year index page, manual token entry, a GUI, solution scaffolding."

## Clarifications

### Session 2026-11-15

- Q: On the last day of a year, should submitting the part-one answer also trigger the automatic "second star" submission that the upstream library does today? → A: Yes, keep the upstream behaviour: after a correct part-one answer on the last day, the account's star count is checked and, when exactly one star is missing, part two is submitted with the text "done".
- Q: Should the default minimum gap and wait limit be exact numbers the tests can check? → A: Yes: the minimum gap is exactly 2.0 seconds and the wait limit exactly 120 seconds (both configurable).
- Q: Must the minimum gap hold when several threads of one running program make requests at the same time? → A: Yes: the gap holds across all threads of one running program, and a test with concurrent threads proves it.
- Q: How does the owner change the gap and the wait limit, and does a different gap per account make sense? → A: The wait limit is a setting of the account, stored with the account's record in the existing users file, with a defined default (120 seconds) when absent. The minimum gap is one value for the whole running program, not per account, because the site sees the combined stream of requests.
- Q: How does the owner change the program-wide minimum gap? → A: By an entry in a program-level configuration file named config.json, kept in the same folder as the users file (the private data folder), read when the program starts; the default (2.0 seconds) applies when the file or the entry is absent. Program-level settings never go in the users file, which keeps only accounts and their own settings (the wait limit).

### Session 2026-11-15 (second pass: all global values in config.json)

- Q: Should the default wait limit for accounts that set none also be a value in config.json, so that the layers are the account's own setting, then config.json, then the built-in 120 seconds? → A: Yes: config.json holds the minimum gap and a default wait limit; an account's own limit overrides the default; the built-in values (2.0 seconds and 120 seconds) apply when the file or an entry is missing.
- Q: When the owner edits config.json or an account's wait limit in a running program, when does the change take effect? → A: The settings are read once when the program starts, and an explicit "reload settings" operation re-reads them; without it a running program keeps the values it started with.
- Q: Should the identification include a contact address? (owner change after planning, replacing the earlier decision of project name and version only) → A: Yes: the identification is the project name and version followed by the owner's public email address in parentheses, for example "advent-of-code/0.1.0 (drotthoff@gmail.com)". The address is a program-level setting in config.json (key contact_email) with the built-in default drotthoff@gmail.com; the owner can change it, and an empty value means the project name and version only. No web address, user name, or token is ever part of it.
- Q: Should config.json be created with the default values the first time it is needed, or only read when the owner has created it? → A: It is created with the default values the first time the settings are read and the file is absent (owner-only, written all at once); an existing file is never created over, changed, or completed by the program.
- Q: Should the program offer functions to change the settings, or does the owner edit the files by hand? → A: It offers functions that validate and write the program-level gap, the program-level default wait limit, and one account's own wait limit (and clearing that account value); hand editing still works and is checked at read time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every request is polite: identified and spaced (Priority: P1)

The workspace owner solves puzzles for one or more accounts. Every request the workspace makes to the Advent of Code site, for any account and of any kind (puzzle page, input, answer, statistics, the lookup of who owns a token), says which program is asking and is never sent closer to the previous request than a minimum gap, however many accounts are in use at the same moment. Advent of Code asks automated tools to identify themselves and not to flood the site; the project rules require both.

**Why this priority**: This is the reason for the feature and a standing project rule (identify, throttle). Without it every other part still works, but the workspace is a poor guest of the site. Submission and unlock awareness build on the same request path.

**Independent Test**: With a fake site that records every request with its time and its identifying header, make a burst of requests of every kind for two different accounts and confirm that each carries the same identification, made of the project name, the version, and the contact address, and that no two requests are closer than the minimum gap; the test uses a controllable clock and takes no real time.

**Acceptance Scenarios**:

1. **Given** any request of any kind for any named user, **When** it is sent, **Then** it carries an identification of the form "project name / project version (contact email address)" and nothing else: no web address, no user name, no token; **Given** the contact address is set to empty, **Then** it is "project name / project version" only.
2. **Given** two requests in a row, **When** the second is about to be sent less than the minimum gap after the first, **Then** it is held back until the gap has passed, and it is sent immediately when the gap has already passed.
3. **Given** two different users making requests in the same running program, **When** they alternate, **Then** the gap is counted between any two requests regardless of the user, so the site never sees a faster rate than the gap allows.
4. **Given** several threads of one running program making requests at the same moment, **When** they all send, **Then** the gap still holds between any two requests, whichever threads sent them.
5. **Given** a first request in a fresh running program, **When** it is made, **Then** it is not delayed.
6. **Given** the owner sets the minimum gap in the program-level configuration file, **When** the program starts and requests are made, **Then** the new gap applies for every account; a value that is not a non-negative number is refused with a clear message when it is set, and ignored with a warning (default used) if the file holds one.
7. **Given** a running program started with one gap, **When** the owner edits the configuration file, **Then** requests keep using the old gap until the owner asks for the settings to be reloaded, and use the new gap from the next request after the reload.
8. **Given** no configuration file exists, **When** the settings are first read, **Then** the file is created with the default gap, the default wait limit, and the default contact address, readable by its owner only; **Given** a file exists (even one missing entries or damaged), **When** the settings are read, **Then** the file is left exactly as it is.
9. **Given** the owner changes the gap, the default wait limit, or the contact address through the settings operation, **When** the value is valid, **Then** it is written to the configuration file with every other entry kept, and applies at once in the running program; **When** it is not a non-negative finite number, **Then** it is refused with a clear message and the file is unchanged.
10. **Given** automated verification, **When** it exercises the gap, **Then** it controls the clock and never really waits.

---

### User Story 2 - Submit an answer and get a clear result (Priority: P1)

The owner submits an answer for a part of a puzzle through the user's puzzle and gets back a result that says what happened (right, wrong with a hint when the site gives one, already solved, known from earlier submissions without asking the site, or not accepted for some other reason), instead of coloured text printed to the terminal and a web browser opening. The result is remembered locally so the same answer is never sent twice and answers that are certainly wrong are not sent at all.

**Why this priority**: Submission is the main interaction with the site that changes anything, and a typed result is what scripts and solutions need. It reuses the local result memory the cache already keeps.

**Independent Test**: With the fake site giving each kind of reply in turn, submit answers for a puzzle and confirm the result kind, the hint, the local memory contents, the number of requests actually made, that no browser opened, and that neither the token nor the submitted answer appears in any log.

**Acceptance Scenarios**:

1. **Given** an unsolved part, **When** the right answer is submitted, **Then** the result says correct, the answer is saved as the part's answer, and the local memory records the submission.
2. **Given** a wrong answer that the site says is too high or too low, **When** it is submitted, **Then** the result says wrong with that hint, and the memory records it.
3. **Given** a wrong answer without a hint, **When** it is submitted, **Then** the result says wrong without a hint.
4. **Given** a part the site says is already complete, **When** an answer is submitted, **Then** the result says already solved.
5. **Given** an answer already submitted before (right or wrong), **When** it is submitted again, **Then** no request is made and the result says it is known from the local memory, with the earlier outcome.
6. **Given** earlier submissions that make a new value certainly wrong (for example higher than a value the site called too high), **When** it is submitted, **Then** no request is made and the result says it is known to be wrong.
7. **Given** a correct answer, **When** the result is returned, **Then** no web browser has been opened.
8. **Given** any submission, **When** its logs and messages are examined, **Then** they contain no token and not the submitted answer.
9. **Given** a reply the program does not recognise, **When** it arrives, **Then** the result says not recognised with the site's own wording, and nothing is recorded as right.
10. **Given** the last day of a year (day 25 up to 2024, day 12 from 2025), **When** the correct part-one answer is submitted and the account holds every star but one, **Then** part two is submitted automatically with the text "done" and the result reports both parts; **When** the account holds fewer stars, **Then** nothing more is submitted and the result says how many stars are still missing.

---

### User Story 3 - A too-soon reply is waited out, within a limit (Priority: P2)

After a wrong answer the site makes the user wait before answering again. When the reply says "too soon" with a time to wait, the submission waits that long, says so, and tries again, as long as the total wait stays within a configurable limit. Beyond the limit it stops at once with an error that carries the remaining wait so the caller can decide.

**Why this priority**: It makes repeated tries convenient and safe, but the feature is useful without it (the caller can retry by hand).

**Independent Test**: With the fake site replying "too soon, 90 seconds left" and then accepting, and with an injectable waiting function and a controllable clock, submit and confirm that exactly the wait was requested once, one message said so, and the second attempt was the one accepted; then give a wait longer than the limit and confirm that no waiting happened and the error carries the remaining wait.

**Acceptance Scenarios**:

1. **Given** a "too soon" reply with a wait inside the limit, **When** the submission continues, **Then** it waits that time through the injectable waiting function, says that it is waiting and for how long, and submits again.
2. **Given** a "too soon" reply with a wait beyond the limit, **When** it arrives, **Then** no waiting happens and an error is raised carrying the remaining wait.
3. **Given** repeated "too soon" replies, **When** the total wait of one call reaches the limit, **Then** the call stops with the same error instead of waiting again.
4. **Given** a "too soon" reply, **When** the local memory is read afterwards, **Then** it does not count as an answer attempt (the value may be submitted again later).
5. **Given** the owner sets the wait limit of an account, **When** a later submission for that account is made, **Then** that limit applies to it and not to other accounts; a value that is not a non-negative number is refused with a clear message when it is set.
6. **Given** an account with no wait limit set, **When** it submits, **Then** the default wait limit applies: the one in the program-level configuration file when it has one, otherwise 120 seconds.
7. **Given** the owner sets or clears an account's own wait limit through the settings operation, **When** the value is valid (or cleared), **Then** the account's record in the users file holds it (or no longer holds it) with every other field kept, and it applies at once in the running program; **When** it is not valid, **Then** it is refused and the file is unchanged.
8. **Given** automated verification, **When** it exercises waiting, **Then** nothing really sleeps.

---

### User Story 4 - A puzzle that is not open yet is never requested (Priority: P2)

Puzzles open at midnight New York time on their December day. Asking for the input, the page, or a submission before that moment would only produce an error page from the site. The workspace instead knows the opening moment, tells the caller how long is left, and makes no request.

**Why this priority**: It saves requests and gives a clear message, but nothing breaks without it.

**Independent Test**: With a controllable clock set before and after a puzzle's opening moment, ask for its input, its page, and a submission, and confirm that before the opening no request reaches the fake site and the error names the remaining time, and that after the opening requests are made normally.

**Acceptance Scenarios**:

1. **Given** a puzzle whose opening moment is in the future, **When** its input, page, or a submission is requested, **Then** no request is made and an error names the puzzle and the time remaining.
2. **Given** the opening moment has passed, **When** the same is requested, **Then** requests are made as usual.
3. **Given** a puzzle, **When** the owner asks how long until it opens, **Then** the answer is the remaining time, or zero when it is already open.
4. **Given** the exact opening moment, **When** a request is made, **Then** the puzzle counts as open.
5. **Given** a year and day that are not a valid puzzle, **When** the opening time is asked, **Then** the existing date validation refuses it before anything else.

---

### Edge Cases

- The site answers a submission with an error status or the connection fails: the error is reported clearly, nothing is recorded as an answer, and no partial file is left.
- The token is dead when an answer is submitted: the existing dead-token behaviour of feature 001 applies unchanged (an error naming the user and how to sign in again, no token shown).
- A submission is made for a part that is not open yet (for example part two before part one is solved): the result says the part is not open and nothing is recorded as an attempt.
- A value that is not an answer (empty, or the text "None", which the upstream library already refuses): refused before any request.
- A part-two answer equal to the part-one answer: refused before any request, as the upstream library does today.
- The owner's clock is wrong: the opening-time guard and the wait use the owner's clock; the site's reply remains the authority, so a puzzle the guard thinks is open but the site refuses simply gets the site's reply.
- Two programs submit at the same time: each writes the local memory all at once, so the memory is always complete; the site's own limits apply between them (the minimum gap is per running program).
- The wait limit is zero for an account: any "too soon" reply for it raises the error at once.
- The users file holds an unusable wait limit (not a number, or negative): it is ignored with a warning and the default applies; other accounts are not affected.
- The owner asks to change a setting while the configuration file is damaged, or for an account that has no recorded account: the change is refused with a message naming the file or account and what to do; nothing is overwritten.
- The configuration file is missing, empty, damaged, or holds an unusable gap or default wait limit: the built-in default applies for each unusable or missing value and a warning names the file (never its content).
- The minimum gap is zero: requests are not delayed (the owner chose no spacing).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every request to the site made through the workspace, of any kind and for any user, MUST carry an identification of the form "project name / project version (contact email address)" and nothing else; it MUST NOT contain a web address, a user name, or any token. The contact address is the program-level setting contact email in the configuration file, defaults to drotthoff@gmail.com, and when set to an empty value the identification is the project name and version only; a value that is not an email address (or that holds a space, a parenthesis, a quote, a comma, or a control character) is ignored with a warning naming the file and the key, and the default is used.
- **FR-002**: The identification MUST be the same for every request in a running program, and MUST be set before the first request is made, whichever module is used first.
- **FR-003**: Before every request (reading or posting), the workspace MUST ensure that at least the minimum gap has passed since the previous request of any user and any thread in the same running program, waiting if needed and not waiting when the gap has already passed; the first request MUST NOT be delayed.
- **FR-004**: The minimum gap is one value for the whole running program (not per account); it MUST default to exactly 2.0 seconds, MUST be configurable by the owner through a program-level configuration file named config.json in the same folder as the users file (read when the program starts and again only on an explicit reload, FR-023; absent file or entry means the default, and an absent file is created with the defaults on first read, FR-024; a damaged file is ignored with a warning that names the file and quotes no content, and the default is used), MUST be refused with a clear message when it is set to something that is not a non-negative number (a bad value found in the file is ignored with a warning and the default used), and MUST use an injectable clock and waiting function so that verification never really waits.
- **FR-005**: The workspace MUST know the opening moment of every puzzle (midnight New York time of its December day) and MUST offer the remaining time until it, which is zero once the puzzle is open.
- **FR-006**: A request for a puzzle's input, page, or answer submission before its opening moment MUST NOT reach the site; it MUST fail with an error that names the puzzle and the remaining time.
- **FR-007**: A user's puzzle MUST offer a submission operation that takes the part and the answer and returns a result; it MUST NOT print coloured text and MUST NOT open a web browser.
- **FR-008**: The result MUST distinguish at least: correct; wrong with a too-high hint; wrong with a too-low hint; wrong without a hint; already solved; known from the local memory (with the earlier outcome); known to be certainly wrong from earlier submissions; part not open; and not recognised (with the site's wording). It carries the site's own message where one was received.
- **FR-009**: When the local result memory already decides the outcome (the same value submitted before, or a value certainly wrong given earlier hints, or a different value when the part is already known to be solved), the submission MUST make no request.
- **FR-010**: A correct answer MUST be saved as the part's answer, and every answer the site judged MUST be recorded in the existing local result memory, written all at once and readable by its owner only; a reply that is "too soon" MUST NOT be recorded as an answer attempt.
- **FR-011**: On a "too soon" reply that gives a time to wait, the submission MUST wait that time (through the injectable waiting function), say that it is waiting and for how long, and submit again, as long as the total time waited by one call stays within the wait limit; otherwise it MUST stop at once, without waiting, with an error that carries the remaining wait.
- **FR-012**: The wait limit MUST be resolved in three layers: the account's own setting (kept with the account's record in the existing users file and owner-readable only like the rest of it), else the default wait limit in the program-level configuration file (FR-004), else exactly 120 seconds; it MUST be refused with a clear message when it is set to something that is not a non-negative number. A bad value found in either file MUST be ignored with a warning that names the account or the file and no content, and the next layer used.
- **FR-013**: No log message, printed text, or error produced by the workspace MUST contain a token or the submitted answer; the submitted answer MUST appear only in the local result memory and, when correct, in the part's answer file.
- **FR-014**: A reply the workspace does not recognise MUST produce the "not recognised" result and MUST NOT be recorded as correct; a failed request (error status or connection failure) MUST raise a clear error, record nothing, and leave no partial file.
- **FR-015**: A dead token during a submission MUST behave as in feature 001 (the same error naming the user and the way to sign in again, never showing the token).
- **FR-016**: Values that are not answers, and a part-two answer equal to the part-one answer, MUST be refused before any request.
- **FR-017**: Statistics and other pages that change over time MUST NOT be cached; no new cached item is introduced by this feature beyond the existing result memory.
- **FR-018**: The way a user's puzzle is obtained (year and day, one named user) and the layout and permissions of the cache of feature 002 MUST NOT change; all new parameters MUST be keyword-only.
- **FR-019**: The upstream library MUST be reached only through the existing single gateway, and guard tests MUST fail when the installed version, or any upstream name or behaviour this feature depends on, changes.
- **FR-020**: Automated verification MUST NOT use the network and MUST NOT really wait; clocks and waits are controlled.
- **FR-021**: Error messages MUST state the cause and what to do next, and MUST NOT show a token.
- **FR-022**: On the last day of a year, after a correct part-one answer, the submission MUST check the account's star count (one request for statistics, which is never cached and counts toward the request gap) and, when exactly one star is missing, MUST submit part two with the text "done" as the upstream library does; the result MUST report both outcomes, and when more stars are missing nothing further is submitted.
- **FR-023**: The program-level and account settings MUST be read when the program starts, and an explicit reload operation MUST re-read both files so that the next request or submission uses the current values; a running program MUST NOT otherwise re-read them. A reload applies the same rules as the first read: a missing, damaged, or unusable file or value is ignored with a warning (naming the file or account and no content) and the built-in default used for that value.
- **FR-024**: When the program-level configuration file is absent, the first read of the settings MUST create it in the private data folder with the default gap, the default wait limit, and the default contact address, readable by its owner only and written all at once; an existing file MUST never be created over, changed, or completed by the program (including a damaged one or one with missing entries); if the file cannot be created, a warning naming the file is logged and the built-in defaults are used without failing.
- **FR-025**: The program MUST offer operations, with keyword-only parameters, to set the program-level gap, to set the program-level default wait limit, to set the contact email address (an empty value clears it), and to set or clear one account's own wait limit. Each MUST validate the value (a non-negative finite number, not a truth value, for the numbers; an email address or an empty value for the contact) before writing and refuse an invalid value with a clear message leaving the file unchanged; MUST write the file all at once, owner-only, keeping every other entry and field; MUST apply the new value at once in the running program; and MUST refuse, with a message naming the file or account and what to do, to change a configuration file that is damaged (it is never overwritten) or an account that has no recorded account yet or does not exist.

### Key Entities *(include if feature involves data)*

- **Request identity**: The identification sent with every request: the project name and version followed by the contact email address in parentheses (the address is a program-level setting; empty means none).
- **Request gap**: The minimum time between any two requests in a running program, shared by all users; a program-level setting in the configuration file with the default of 2.0 seconds.
- **Settings reload**: The explicit operation that makes a running program re-read config.json and the accounts' own settings.
- **Program configuration**: The program-level settings file, named config.json and kept in the private data folder beside the users file; this feature adds the request gap, the default wait limit, and the contact email address; an absent file is created with the built-in defaults (2.0 seconds, 120 seconds, and the owner's public address) on first read, and a missing entry in an existing file means the built-in default. It holds no token and no account data.
- **Opening moment**: The instant a puzzle becomes available; the remaining time until it is what the owner and the guard see.
- **Submission result**: What one submission produced: its kind, an optional hint, the site's message, and the earlier outcome when it came from memory.
- **Result memory**: The existing record of every judged submission of a puzzle for one account, kept in the account's year folder.
- **Wait limit**: The longest total time one submission call may spend waiting out "too soon" replies; an optional setting in the account's record with the default of 120 seconds.
- **Account settings**: The optional values kept with an account's record in the users file; this feature adds the wait limit, and a missing value means the program-level default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across a test that makes every kind of request (page, input, answer, statistics, owner lookup) for two accounts, 100% of the recorded requests carry the same identification and it contains the project name, the version and the contact address and nothing else.
- **SC-002**: In a burst of at least 20 requests alternating between two accounts and sent from at least 4 concurrent threads, the recorded spacing between any two consecutive requests is at least the configured gap in 100% of cases, and the first request is not delayed.
- **SC-003**: For a puzzle that has not opened yet, 0 requests reach the site for its input, page, or submission, and the error states the remaining time.
- **SC-004**: Every reply type the fake site can send for a submission (right, too high, too low, wrong, already complete, too soon, part not open, unrecognised, error status) maps to exactly one result or error, in 100% of cases.
- **SC-005**: Submitting a value already judged, or certainly wrong, makes 0 requests.
- **SC-006**: A "too soon" reply within the limit ends in the accepted outcome after exactly the requested wait and one message; beyond the limit it ends with the error after 0 seconds of waiting.
- **SC-007**: Scanning all logs, messages and errors of a full submission scenario finds 0 tokens and 0 occurrences of the submitted answer.
- **SC-008**: The whole automated verification of this feature performs no real waiting and no network access (the suite's wall-clock time grows by under 5 seconds for it).
- **SC-009**: Unchanged behaviour: the whole existing suite of features 001 and 002 passes unchanged, with the cache layout and permissions identical.
- **SC-010**: After a settings reload, 100% of the next requests and submissions use the new values, and before it 100% still use the values read at start.
- **SC-011**: After the first read with no configuration file, the file exists, is readable by its owner only, and holds the defaults; for an existing file (valid, damaged, or incomplete) its bytes are identical before and after every read.
- **SC-012**: Every invalid value offered to a settings operation is refused with the file bytes unchanged in 100% of cases, and every valid one leaves all other entries and fields unchanged.

## Assumptions

- The project's own name and version are the ones the project already declares. The contact address is the owner's public email address, kept as the built-in default and as a setting in config.json; the repository is therefore expected to hold that public address in the source (the owner's decision), and the owner can clear or change it without code changes.
- The minimum gap is a program-level setting kept in config.json beside the users file and read when the program starts (and again on an explicit reload or through a settings operation); it applies to all accounts; no state file is kept between programs. The default wait limit is a second program-level setting in config.json, and an account may override it with its own optional field in the users file of feature 001; files and accounts recorded before this feature keep working unchanged, and the feature-001 rules for the users file (owner-only, all-or-nothing writes) still hold.
- The configuration file follows the same rules as the other private files: readable by its owner only, written all at once, never holding a token; the request gap, the default wait limit, and the contact email are the only program-level settings this feature adds.
- Advent of Code's puzzle opening time is midnight New York time on the puzzle's December day for every year; the site, not this feature, remains the final judge of whether a puzzle is open.
- The local result memory and the per-part answer files of feature 002 are reused as they are; a "too soon" reply is never recorded in that memory (decided in planning, research R-05), and older memory files that contain such records stay valid because they are skipped when read.
- The final-day automatic "second star" submission of the upstream library is kept (clarification 2026-11-15); the last day is day 25 up to 2024 and day 12 from 2025.
- FR-013 holds because the submission does not use the upstream methods that log the posted or saved answer (research R-07). One known residual stays outside this requirement and is unchanged by this feature: the upstream library logs the answers it reads from a fetched solved page when it saves them (when a page or an answer is looked up, not when an answer is submitted).
- Out of scope: caching pages that change, the year index page, manual token entry, a GUI, and solution scaffolding.
- Automated verification uses a fake site on the loopback address and controlled clocks; acceptance on a real account is manual and recorded only from the owner's reports.
