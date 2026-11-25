# Contract: Errors (feature 004)

All derive from `UserError`; messages name the fix and never contain a token (at most the last four
characters where a token must be identified).

## New

| Error | Raised when | Message states |
|-------|-------------|----------------|
| `NameNotDerivableError(provider)` | the provider is unknown or unsupported, so no derived name exists | which provider was found; sign in again with github, google, twitter or reddit, or retry |
| `NeedsSignInError(name)` | an operation needs a verified account (for example `align_user_name`) and the entry has none | the entry needs `sign_in()` (or a first puzzle request) first |
| `NameInUseError(name)` | the derived name is used by an entry that has no verified account | which entry uses it (it is named as the wanted name); remove it (`remove_user`) or sign in to it, then retry |
| `NoTokenEnteredError` | `enter_token` received an empty or whitespace-only value | no token was entered; nothing was stored |

## Reused with the same meaning

`DuplicateTokenError` (token held by another name, including the two-entry conflict), `AccountAlreadyRegisteredError`
(account held under another name), `UnknownUserError` (lists known names), `InvalidUserNameError`,
`DamagedTokenFileError` (now naming `accounts.json`, or a damaged legacy file during migration), `LockTimeoutError`,
`ExpiredTokenError`, `VerificationUnavailableError`, `NotInteractiveError`, `NoDisplayError`, `LoginTimeoutError`,
`BrowserClosedError`, `BrowserStartError`, `AccountMismatchError` (refresh of a named account).

## `name=None` during a sign-in

`sign_in()` has no local name yet, so `LoginTimeoutError`, `BrowserClosedError`, `ExpiredTokenError`, `VerificationUnavailableError` and `AccountNotRecordedError` accept `name=None`; their messages then say `sign_in()` or `enter_token()` instead of `refresh_token(name=...)` and do not mention a user. Messages for a named user are unchanged.
