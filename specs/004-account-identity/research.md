# Research: Account Identity and Sign-In

Decisions for the design. Each has Decision, Rationale and Alternatives considered. Nothing is left
unresolved.

## R-01 The combined file

- **Decision**: `aoc-data/accounts.json`, mode 0600, one JSON object
  `{"format": 1, "accounts": {"<name>": <entry>}}`. An entry is
  `{"token": str, "provider": str, "account_name": str, "account_id": str, "wait_limit": number}`.
  `provider`, `account_name` and `account_id` appear together or not at all (none = needs
  sign-in); `token` may be `""` only for an entry that was registered without one (legacy);
  `wait_limit` is optional and is validated by the site settings reader as before; unknown
  entry keys are kept on rewrite. Written with the existing `write_private_atomic` under the
  existing lock file `.tokens.lock`.
- **Rationale**: one atomic write changes an entry completely (the clarified requirement);
  keeping the lock file means an old and a new program can never write at the same moment;
  a `format` number leaves room for a later change.
- **Alternatives**: keeping two files with a write-order protocol (rejected by the owner);
  a SQLite file (new moving part, not needed for a handful of entries); reusing the name
  `users.json` for the new format (confusing during migration, because both old files must be
  readable as they were).

## R-02 Store classes stay as views over the combined file

- **Decision**: the shared low-level pieces (name rules, lock, `JsonStore`, record checks) move to `store_core.py`, which `store.py` re-exports, so `accounts.py` and `store.py` never import each other (decided during slice C3). `TokenStore` and `AccountStore` keep their public methods (`names`, `token_for`,
  `add`, `replace`, `check_available`, `remove`; `get`, `set`, `set_wait_limit`,
  `record_verified`, `name_for_account`, `remove`) but each is a thin view that reads and writes
  the combined file through `AccountsFile`. Operations that must change several fields of one
  entry, or several entries, in one write live on a new `AccountBook` in `book.py` (`register`, `rename`,
  `remove_entry`).
- **Rationale**: callers in `registry.py`, `acquire.py`, `models.py`, `site/settings.py` and
  about 35 test files keep working; the new rules get one place.
- **Alternatives**: one new class replacing both (large test churn); leaving both classes on
  separate files (loses the single write).

## R-03 Migration at the first read

- **Decision**: `AccountsFile.read()`:
  1. If `accounts.json` exists, read and validate it (damaged means `DamagedTokenFileError`, as
     today, naming the file).
  2. Else if neither old file exists, the result is empty (no file is created by a read).
  3. Else (an old file exists): take the lock with the normal timeout; re-check that
     `accounts.json` is still absent; read both old files with the old validators (a damaged old
     file raises `DamagedTokenFileError` and nothing is created); build the entries from the names
     in `tokens.json` (an account record in `users.json` with no token entry is not carried: it was
     already invisible to `list_users` and stays only in the backup), attaching each account record
     (including `wait_limit`); write `accounts.json` atomically; read it back and compare; return
     it. The old files are never modified, renamed or deleted, and are never read again once
     `accounts.json` exists.
  4. The settings reader of feature 003 (`_read_account_limits`, run on the first request) reads through the same function, so it is also a first-read trigger and migrates the same way.
  5. If the lock times out, the folder is not writable, or the check fails, return the view built
     from the old files without creating anything and log one warning naming the file (never a
     value); the next read tries again.
- **Rationale**: the owner chose automatic migration at the first read; the lock and the re-check
  make two concurrent first reads safe and idempotent; nothing is lost because the old files stay.
- **Alternatives**: an explicit migration command, or migration at the first change (both offered
  to the owner and not chosen).

## R-04 Naming function

- **Decision**: `derive_name(*, details, taken=())` in `naming.py`, pure. Steps: refuse a provider
  that is not github, google, twitter or reddit (`NameNotDerivableError`); `unicodedata.normalize("NFKD", account_name)`
  then `encode("ascii", "ignore")`; lower-case; `re.sub(r"[^a-z0-9]+", "-", text).strip("-")`; empty
  or `unknown` becomes `account` and always takes a suffix; base is `<provider>-<slug>`, cut to 32
  characters with a trailing hyphen removed; if `base` is in `taken` (names held by *different
  verified accounts*) or the slug is `account`, add `-` plus the last 4 digits of the account id
  (all digits when fewer), growing by one digit per attempt until the name is not in `taken`; the
  base is cut so that base plus suffix is at most 32 characters.
- **Rationale**: deterministic, testable, matches the existing `NAME_PATTERN`; the account id is
  unique, so the suffix loop ends.
- **Alternatives**: transliteration libraries (new dependency, rejected); always appending the id
  (ugly names); hashing (unreadable).
- **Properties** (hypothesis): matches `NAME_PATTERN`; length at most 32; never ends in `-`;
  same input gives the same output; two different ids never give the same name in one `taken` set.

## R-05 Registration decision as a pure function

- **Decision**: `plan_registration(*, entries, details, token)` in `registration.py` returns one of
  `Create(name)`, `ReplaceToken(name)`, `Adopt(old_name, new_name)`, `RecordAccount(name)` (adopt
  where old and new names are equal) or `Refuse(error)`. With `holder_of_account` = the name whose
  account id equals `details.account_id` and `holder_of_token` = the name whose token equals `token`:
  0. an empty token is never "held": entries with `""` are ignored when looking for `holder_of_token`, and an empty token never matches a verified token.
  1. provider unusable: `Refuse(NameNotDerivableError)`.
  2. account registered: if the token is held by nobody or by the same name, `ReplaceToken(name)`;
     if held by a different name, `Refuse(DuplicateTokenError)` (this covers the clarified case of
     two entries conflicting).
  3. account not registered: if a never-verified entry holds the token, derive the name with
     `taken` = names of other verified accounts; if the derived name is used by a *different*
     never-verified entry, `Refuse(NameInUseError)`; else `Adopt` (or `RecordAccount` when the names
     are equal). If a verified entry holds the token, `Refuse(DuplicateTokenError)`.
  4. otherwise derive the name; used by a never-verified entry: `Refuse(NameInUseError)`; else
     `Create(name)`.
- **Rationale**: the four clarifications and FR-005, FR-005a, FR-010, FR-011 live in one
  table-tested function; the I/O wrapper only applies the result in one write.
- **Alternatives**: scattering the rules in the store methods (hard to test, easy to diverge).

## R-06 Entry points

- **Decision**: extract from `acquire.py` one helper `collect_session(...)` (opens the window, waits
  for the session cookie, closes the window; the current `_wait_for_session`, `_opening_line`,
  `_close` logic and preconditions). `sign_in(...)` calls it, verifies the token (`verify_token`),
  and applies `plan_registration` through `AccountBook.register`; `refresh_token(name=...)` keeps its
  behaviour but finishes with one `AccountBook` write instead of two separate store writes.
  `enter_token(*, prompt=getpass.getpass, owner_of=aocd_get_owner)` in `manual.py` requires the
  same interactive terminal, reads the token with the injected prompt, strips whitespace, refuses
  empty (`NoTokenEnteredError`), registers the token with `TOKEN_FILTER` before verifying, verifies,
  and applies the same registration. Both return a `Registration(name, account, outcome)`.
- **Rationale**: one browser path and one registration path (DRY); the prompt is injectable, so
  tests never need a terminal; results carry no token.
- **Alternatives**: a separate sign-in implementation (duplicates the cleanup rules that feature
  001 got right).

## R-07 Alignment and listing

- **Decision**: `UserSummary` gains `needs_sign_in: bool` and `matches_account: bool` (a returned
  field, so callers and tests do not parse text; resolves the point left open in the clarify run).
  `align_user_name(*, name)` takes one name per request (no bulk): unknown name is refused with the
  known names; an entry needing sign-in raises `NeedsSignInError`; the derived name is computed with
  `taken` = other verified accounts' names; equal to the current name returns
  `AlignResult(changed=False)`; used by a never-verified entry raises `NameInUseError`; otherwise
  `AccountBook.rename` moves the whole entry in one write. `list_users()` changes nothing except the
  one-time migration of R-03.
- **Rationale**: the spec's FR-017 to FR-021; one name per request keeps the migration of `uat-a`
  and `uat-b` explicit and reviewable.

## R-08 Public interface and tests

- **Decision**: remove `add_user` and `replace_token` from `framework.users` (`__init__.py` and
  `__all__`) and from `registry.py`; add `sign_in`, `enter_token`, `align_user_name`, `derive_name`
  and the result types; add `NameNotDerivableError`, `NeedsSignInError`, `NameInUseError` and
  `NoTokenEnteredError` (the other refusals reuse `DuplicateTokenError`,
  `AccountAlreadyRegisteredError`, `UnknownUserError`, `DamagedTokenFileError`, `LockTimeoutError`).
  The test helper `make_user` and the user conftest write entries straight into the combined file
  through `AccountBook`/`AccountsFile` (the store views keep `TokenStore.add` and `.replace` for
  tests and internal use). Public-API tests that list the exported names are updated first.
- **Rationale**: nothing outside this repository calls the removed functions; the stores keep their
  internal methods, so the churn stays small.

## R-09 Feature 003 interaction

- **Decision**: `framework/site/settings.py` reads the accounts' own wait limits through the
  combined view (`AccountStore` view over `AccountsFile`); `set_account_wait_limit` still calls
  `account_store().set_wait_limit`. A damaged combined file gives the same warning as a damaged
  users file did (the message names `accounts.json`). The feature 003 contract
  `contracts/config-format.md` and acceptance cases UAT-44 and UAT-45 receive a note (a later docs
  step) that `wait_limit` now lives in `accounts.json`, and the steps that edited `users.json` are
  rewritten.
- **Rationale**: behaviour stays identical for the site code; only the file changes. The first request can therefore trigger the migration (R-03, step 4).

## R-10 aocd compatibility check (done, read-only)

- **Finding**: in the installed aocd, `tokens.json` in `AOCD_CONFIG_DIR` is read only by its own
  `aocd-token` scraper command (`aocd/cookies.py`, `scrape_session_tokens --check`); the library
  calls this project makes (puzzle, user, cache) take the token we pass in and never read that file.
  `token2id.json` is aocd's own memo and is untouched.
- **Decision**: the combined file no longer offers aocd's flat token map; accepted. The storage
  contract records the loss (the scraper command will not see our tokens, which this project never
  uses; it must not be run against `aoc-data/`).

## R-11 Documents

- **Decision**: `contracts/storage-format.md` of this feature supersedes feature 001's for the
  stored files; the feature 001 spec and the README get supersede notes in a later docs step
  (FR-025); `quickstart.md` gives developer commands and the owner's PowerShell 7 acceptance sketch
  (sign in, list, align `uat-a` and `uat-b`, hash the old files before and after the migration,
  modes, no token anywhere).
