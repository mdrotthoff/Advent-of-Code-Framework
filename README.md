# Advent-of-Code

Workspace for the local framework (`aoc_framework`) that is also an installable package, `advent-of-code-framework` (see [The framework package](#the-framework-package)).

## Development

Python 3.13, 3.14 and 3.15 are supported; 3.15 is the development default (`.python-version`). The interpreters are managed with [uv](https://docs.astral.sh/uv/) and the older two can be installed into the git-ignored `python/` folder (`uv python install 3.13 3.14 3.15 --install-dir python`, one environment per version in `python/venv-<version>`). CI runs `lint` and `test` once per version. Ruff, Pyrefly, Spec Kit (`specify`) and pre-commit are used from the global install.

```bash
uv sync                          # create .venv and install dependencies
uv run pytest                    # tests (tests/)
ruff check . && ruff format .    # lint + format
pyrefly check                    # secondary type check
pre-commit install               # enable git hooks
```

Layout: `src/aoc_framework` (local aocd enhancements: `users`, `cache`, `site`; puzzle solutions live in their own repository), tests in `tests/` (the testing standard is [PYTEST.md](PYTEST.md); the Python and logging standards are [PYTHON.md](PYTHON.md) and [LOGGING.md](LOGGING.md)), project documents in `docs/`, and repository scripts in `tools/` (not a package, not built into the distribution; `tools/session_snapshot.py` writes the shutdown snapshot of [docs/session-handoff.md](docs/session-handoff.md), tested in `tests/tools/`).
Framework functions and methods accept positional arguments in the documented order (every parameter is positional-or-keyword); the project's own code and tests call framework functions and methods by keyword, every argument named (constitution Principle VI).
Runtime data (tokens, cached pages, puzzle inputs, and the settings file `config.json`) lives in `aoc-data/`, organised by account and year (see [Page caching](#page-caching) and [Site interaction](#site-interaction)), and is gitignored; never commit puzzle text or inputs.


## The framework package

The repository has one project file. It describes the distribution **`advent-of-code-framework`**, imported as **`aoc_framework`** (MIT licence, Python 3.13 or later, POSIX systems only: it uses file locks and owner-only modes). Only `aoc_framework` is built into it: the solutions (`aoc`) and helpers (`utils`) stay in the repository, the framework imports nothing from them, and there is no command-line program.

```bash
uv build                                     # a wheel and a source distribution in dist/ (git-ignored)
uv pip install dist/advent_of_code_framework-*.whl    # into any environment, with no repository present
```

Building runs locally and publishes nothing. The wheel contains only the framework, its metadata and the licence; the source distribution also holds this README and the project file. The build tool is part of uv, so no network is needed for it. The project lives at https://github.com/mdrotthoff/Advent-of-Code-Framework (the links in this README that point into the repository are relative and work there, not on a package page). A clone made before the project was renamed updates its remote with `git remote set-url origin git@gitlab.rotthoff.home:advent-of-code/advent-of-code-framework.git`.

The framework also works from a **source copy**: copy the folder `src/aoc_framework` anywhere and put its parent folder on the import path (`PYTHONPATH=/path/to/parent`); install the three dependencies first (`advent-of-code-data`, `aocd-example-parser`, `urllib3`), because the copy is self-contained with respect to this repository, not with respect to third-party libraries. An extracted source distribution counts as a checkout (it has `src/aoc_framework` beside `pyproject.toml`), so it keeps its data in `aoc-data/` beside it. The installed package and a source copy choose their data folder explicitly: see [Choosing the data folder](#multi-user-support). Solutions that imported the earlier name `framework` need `aoc_framework` instead.

The version is `aoc_framework.__version__` and is the same everywhere: in a checkout, in a source copy, installed, and in the identification text sent to Advent of Code.

### Installing

The package is published only to this project's own GitLab package registry; the GitHub Release files below are unchanged copies of its files. The registry can be read without credentials (its access level is public; the project itself stays private), so installing a version needs no user name and no token:

```bash
uv pip install advent-of-code-framework \
    --index gitlab=http://gitlab.rotthoff.home/api/v4/projects/79/packages/pypi/simple \
    --allow-insecure-host gitlab.rotthoff.home
```

The named index is used for this package; the other dependencies still come from the default index. `--allow-insecure-host` is needed because the project address is plain `http`. The registry holds only versions that the manual `publish` job uploaded (see "Maintaining"). If the owner switches the registry back to project members only, installing needs GitLab credentials again.

The **Git route** installs a tagged version from the public GitHub repository, with no registry: `uv pip install git+https://github.com/mdrotthoff/Advent-of-Code-Framework.git@vX.Y.Z`. The repository is public, so this route needs no credentials. It works for a version that has a tag `vX.Y.Z` on `main` (see the release flow in `docs/working-agreements.md`).

The **Release files on GitHub** route installs the wheel attached to the GitHub Release of a tag: `uv pip install https://github.com/mdrotthoff/Advent-of-Code-Framework/releases/download/vX.Y.Z/advent_of_code_framework-X.Y.Z-py3-none-any.whl`. They are the same files as the registry (copied from it with the same sha256, never built again), and the route needs no credentials. Versions from 0.4.0 on have a release.

### Framework boundary

Automated guards keep the framework movable and installable: no module of `src/aoc_framework` imports `aoc` or `utils`, relative imports stay inside the package, third-party imports are limited to the declared dependencies, dynamic imports happen only at the one listed place, and the only files read outside the package are the project file (to find a checkout's data folder), the data folder and the Firefox probe of the sign-in. The tests of the framework follow the same boundary. The permitted entries live in **one** file, `tests/aoc_framework/package/allowlists.py`; a failing guard names the file, the line and the rule and points to that file. Keep a data folder that lies inside a git work tree gitignored.

### Maintaining

- **Version bump and change log:** each feature is one MINOR release. In the feature's close-out merge request write the entry's body (`### Added`, `### Changed`, `### Fixed` and so on, each with `- ` bullets) to a file and run `uv run python -m tools.release --summary FILE` (`tools/release.py`; a dry run that prints the plan and the entry), then add `--apply` to write `src/aoc_framework/_about.py`, `pyproject.toml`, `uv.lock` and `CHANGELOG.md` together (`--bump patch` for a fix-only release). In `uv.lock` only the `version` line of the project's own entry changes, and the script then confirms with `uv lock --check --offline` that the lock still matches, so it needs no network and resolves nothing. The script never commits or tags. By hand: edit `VERSION` in `_about.py` and `version` in `pyproject.toml` together, run `uv lock` and add the `CHANGELOG.md` entry; guards fail when the package, the project file and `uv.lock` differ (V1) or when the newest change-log entry is not the version (V2) and say so. While the major number is 0, a MINOR bump may break. See `docs/working-agreements.md`.
- **Release and publishing:** the release flow end to end (the change-log entry, the audit of the whole history, the tag, the manual `publish` job and the install check) is in `docs/working-agreements.md`, section 7. Publishing is only to this project's own registry.
- **New dependency:** add it to `pyproject.toml`, run `uv lock`, add its import name to the allow-list and its distribution name to the table in `tests/aoc_framework/package/allowlists.py`, and amend the constitution (Principle I and the Additional Constraints list the approved runtime dependencies).
- **uv or `uv-build` bump:** change `.gitlab-ci.yml`, the dev dependency group and `[build-system]` together.

## Licence

MIT, `Copyright (c) 2026 David Rotthoff` (see `LICENSE`). This licence covers this repository's own code only; Advent of Code puzzle text and inputs are not included and are never committed or redistributed.

## Multi-user support

"Multi-user" means several Advent of Code **accounts** held by one owner (for example one through GitHub, one through Reddit, one through Google), not several people. Each account has a short local name, its own token, and its own cached puzzle data. The local name is **derived from the account, never typed**: `<provider>-<account name>`, for example `github-mdrotthoff`, `reddit-drotthoff` or `google-david-rotthoff` (lower-case letters, digits and hyphens, at most 32 characters; when a different account already holds the name, the end of the account id is added). Every call names its account: there is no default user, and `AOC_SESSION` and aocd's own token file are never used. Tokens are never printed or logged (at most the last four characters appear in messages), and an account is created only after Advent of Code has verified its session.

Run these from the project root (`uv sync` has installed the framework into `.venv` as an editable package, so `uv run` finds `aoc_framework`):

```bash
# sign in: an ordinary Firefox window opens (needs an interactive terminal and a display);
# sign in with any provider; the account is created under its derived name
uv run python -c "from aoc_framework.users import sign_in; print(sign_in())"
# no display or no Firefox: paste the session token into a hidden prompt instead
uv run python -c "from aoc_framework.users import enter_token; print(enter_token())"
# list the accounts: needs_sign_in and matches_account for each (no token is shown)
uv run python -c "from aoc_framework.users import list_users; print(list_users())"
# an expired token for a named account
uv run python -c "from aoc_framework.users import refresh_token; print(refresh_token(name='github-me'))"
# rename an older, hand-chosen name to the name derived from its account
uv run python -c "from aoc_framework.users import align_user_name; print(align_user_name(name='uat-a'))"
```

In solution or framework code:

```python
from aoc_framework.users import get_user, guard_dead_token

user = get_user(name="github-me")  # name is required
puzzle = user.puzzle(year=2025, day=1)  # an aocd Puzzle bound to this user only
# an expired token names refresh_token(name='github-me')
with guard_dead_token(user=user):
    data = puzzle.input_data
```

Also available: `remove_user(name=..., purge_data=False)` (removing a user never deletes another user's data), `check_token`, `derive_name`, and `configure_aocd`. (`add_user` and `replace_token` still exist inside `aoc_framework.users.registry` for the stores and the tests, but they are not part of the public interface: they would create an entry that Advent of Code never verified.)

Runtime data lives in the private, gitignored `aoc-data/` folder: one file, `accounts.json` (mode 0600), holds every account's local name, token, recorded account (provider, account name, account id) and own settings such as `wait_limit`; each change is one atomic write, so a token and its account are never left apart. There is one `<account id>/` folder per account, holding a folder for each puzzle year. `accounts.json` replaces the two files of earlier versions (`tokens.json` and `users.json`): the first read creates it from them, automatically, and the old files are then left exactly as they were as a backup (the code never reads, changes or deletes them again). Do not open or paste `accounts.json`: it holds tokens. See [the quickstart](specs/001-multi-user-support/quickstart.md) and [the feature 004 quickstart](specs/004-account-identity/quickstart.md) for the checks that prove it works.

**Choosing the data folder.** In a checkout the folder is `aoc-data/` beside `pyproject.toml`. An installed package or a copy of `src/aoc_framework` has no repository next to it, so choose the folder yourself, in this order: `configure_aocd(data_dir=...)` (call it before first use), then the environment variable `AOC_FRAMEWORK_DATA_DIR`, then (checkout only) `aoc-data/`; the value must be an absolute path. With none of them an operation that needs the folder stops with `DataFolderNotFoundError` and creates nothing; importing the framework never raises or creates anything. Use a dedicated folder: it becomes owner-only (0700), and a folder that already holds other files, is not yours, is not writable or lies inside the package is refused (`DataFolderRejectedError`) before anything is written. A second `configure_aocd` naming a different folder is refused too. A raw `AOCD_DIR` left by another aocd installation is **ignored**: this framework never reads it. A data folder inside a git work tree must be gitignored; tokens are never to be committed.

### Signing in (the browser login)

`sign_in()` opens an **ordinary Firefox window** (no automation, a new temporary profile) at the Advent of Code login page. Sign in with any provider, Google included; leave the window alone. As soon as the sign-in finishes (usually within a minute) the tool says `Signed in; closing the window.`, closes it, and deletes the temporary profile. Only the `session` cookie of that profile is read, from a private copy of its cookie files (Firefox keeps the live file locked while it runs). If Firefox does not close within a few seconds you are asked to close it; after about 60 seconds the profile is kept (owner-only) and its path printed. Your own Firefox profile is never opened. If Firefox exits within about two seconds of starting, the error says so, with its exit status and its last error message (`BrowserStartError`); with a snap Firefox the profile is placed under `~/snap/firefox/common/` because a snap cannot use `/tmp`. To choose the program or folder: `partial(plain_firefox_factory, firefox=Path(...))`. Signing in again with an account that is already registered replaces its token under its existing name; `refresh_token(name=...)` does the same for a named account and refuses a token from a different account unless you pass `allow_owner_change=True`.

### Entering a token by hand

On a machine with no display or no Firefox, `enter_token()` reads the `session` cookie value from a **hidden prompt** in an interactive terminal (copy it from your browser's developer tools; never put it on a command line or in an environment variable). The token is verified with Advent of Code before anything is stored, and the account is then registered exactly as by `sign_in()`. Leading and trailing whitespace is removed; an empty entry stores nothing.

### Signing in with Google

Google works: the window is an ordinary one, not under automation control. An automated browser (Selenium) was tried first and removed, because Google refuses to sign in from a browser that identifies as automated ("This browser or app may not be secure", issue #2) and the tool does not try to hide automation.

### Names that no longer match

`list_users()` marks an entry whose name is not the one derived from its account (`matches_account=False`) and an entry that was never verified (`needs_sign_in=True`). A name never changes by itself, even if the provider renames the account. `align_user_name(name=...)` renames one entry to its derived name in one atomic write; the token, the account, the wait limit and the cached data stay with the account.

## Page caching

`user.puzzle(year=..., day=...)` returns a `CachedPuzzle`, an aocd `Puzzle` that keeps its files by account and year. Use it exactly like an aocd puzzle.

```text
aoc-data/                                 private (0700)
├── prose/<year>/<year>_<DD>_prose.0.html           shared: the initial puzzle page, cleaned
├── examples/<year>/<year>_<DD>_examples.json       shared: example inputs and expected answers only
└── <account id>/<year>/                            private to one account
    ├── <year>_<DD>_input.txt   <year>_<DD>a_answer.txt   <year>_<DD>b_answer.txt
    ├── <year>_<DD>_post.json   <year>_<DD>_prose.1.html  <year>_<DD>_prose.2.html
```

- **What is shared.** Only the initial puzzle page (puzzle text without the page header, your name, or any answer) and the example data (example inputs and their expected answers, no page text) are shared between accounts, so the first account to need them pays for the request and the others reuse them. Everything else, including the pages saved after solving a part, contains one account's answers or input and is never read for another account, even by aocd's own cross-account lookups.
- **Nothing expires.** Cached items are never refreshed or removed on their own. Refresh explicitly: `puzzle.refresh_initial_page()` fetches the initial page again (not possible for an account that already solved part one), and `puzzle.refresh_examples()` fetches the account's current page once and replaces the example parts it supplies. Part-two examples appear once an account that solved part one has its solved page saved (for example after `puzzle.answer_a`).
- **Cleaning up.** `remove_user(name=..., purge_data=True)` removes that account's folders only; the other accounts and the shared folders are untouched.
- **Old files.** Files in the flat layout of feature 001 (`aoc-data/<account id>/<year>_<DD>_*`) are ignored, never read, moved or deleted, and can be deleted by hand.
- **Safety.** Folders are owner-only, files are written all-or-nothing, and a damaged or empty cached file is treated as missing. No token is ever written to the cache.
- **Limitation.** Example data keeps inputs and expected answers only; `Example.extra` is not stored.

See [the quickstart](specs/002-page-caching/quickstart.md) for the checks that prove it works.

## Site interaction

Every request to adventofcode.com goes through one policy, installed on aocd's client when `aoc_framework.users` is first imported, so it holds whichever module you use first.

- **Identification.** Every request, of any kind and for any user, carries `User-Agent: advent-of-code-framework/<version> (drotthoff@gmail.com)`: the distribution name and version, which the package itself carries (`aoc_framework.__version__`, never read from the project file), and a contact address. The built-in contact (`DEFAULT_CONTACT_EMAIL`) is the owner's public address, so change it with `set_contact_email(address=...)` before you use the package yourself; set `contact_email` to an empty text to send the name and version only. It never holds a web address, a user name, or a token.
- **Spacing.** At least `request_gap` seconds (default 2) pass between any two requests of the running program, whichever user or thread makes them. The first request is not delayed.
- **Locked puzzles.** A puzzle opens at midnight New York time on its December day. Before that no request is made for its input or page, and the call raises `PuzzleNotUnlockedError` naming the puzzle and the time left. `puzzle.time_until_unlock()` and `puzzle.is_unlocked()` answer without any request; cached data keeps working offline.

### Settings

`aoc-data/config.json` holds the program-level values. It is created with the defaults the first time the settings are read (owner-only, written all at once). A read never changes it afterwards: a missing key, an unusable value or a damaged file is ignored with a warning, and only the owner's explicit [`repair_settings`](#repairing-the-settings-file) changes it.

```json
{
  "contact_email": "drotthoff@gmail.com",
  "default_wait_limit": 120.0,
  "request_gap": 2.0
}
```

An account's own `wait_limit` (seconds) is an optional field of its entry in `accounts.json`. The wait limit that applies is the account's own, else `default_wait_limit`, else 120 seconds. A value that is not a finite, non-negative number (or a contact that is not a simple address) is ignored with a warning that names the file and the key or account, never the value, and the default for that value is used.

The settings are read once; change them with these operations, which check the value first, keep every other entry, write the file all at once, and apply at once in the running program:

```python
from aoc_framework.site import (
    clear_wait_limit,
    reload_settings,
    set_contact_email,
    set_default_wait_limit,
    set_request_gap,
    set_wait_limit,
)

set_request_gap(seconds=3)
set_wait_limit(name="me", seconds=300)  # this account only
clear_wait_limit(name="me")  # undoes it
set_contact_email(address="")  # name and version only
reload_settings()  # after editing the files by hand
```

A bad value raises `InvalidSettingError` and changes nothing; a damaged `config.json` or `accounts.json` raises `SettingsFileDamagedError` or `DamagedTokenFileError` and is left as it is; an unknown user raises `UnknownUserError`, and a user whose account is not recorded yet raises `AccountNotRecordedError`.

#### Repairing the settings file

```python
from aoc_framework.site import repair_settings

print(repair_settings(dry_run=True))  # reads only: says what would be done
print(repair_settings())  # does it
```

`repair_settings` is explicit and owner-invoked: it is never called by a read, a setter, a test or background code. A missing `config.json` is created with the defaults; a missing key is added; an unusable value is replaced by its default; valid values and unknown keys are kept. A whole file that is damaged (empty, not text, not JSON, not an object) is first kept as a new backup `config.json.damaged-<UTC time>` next to it (owner-only, never overwritten) and then replaced by the defaults. It works under the shared lock, writes all at once, reloads the settings of the running program, and its report (`RepairReport`) names keys and files, never a value; a second run finds nothing to do. The framework never deletes a backup: remove old backups by hand. A folder chosen by `AOC_FRAMEWORK_DATA_DIR` whose `config.json` is damaged is accepted for the repair only (every other check stays).

### Submitting an answer

```python
result = user.puzzle(year=2024, day=1).submit_answer(part="a", value=12345)
result.kind  # a SubmitKind
result.message  # the site's own wording
```

`submit_answer` does not use aocd's `_submit`: it prints nothing, opens no web browser, and never logs the token or the answer. It accepts `"a"`, `"b"`, `1`, or `2` for the part, and turns numbers into text.

| Kind | Meaning | Request made | Recorded in `post.json` |
|------|---------|--------------|-------------------------|
| `CORRECT` | The site accepted it (the answer is saved as the part's answer) | yes | yes |
| `WRONG_TOO_HIGH`, `WRONG_TOO_LOW`, `WRONG` | The site rejected it, with its hint if any | yes | yes |
| `ALREADY_SOLVED` | The site says the part is already complete | yes | yes |
| `KNOWN_RIGHT`, `KNOWN_WRONG` | Decided from the local memory (`previous` holds the earlier outcome): a value sent before, or one that earlier hints or a recorded answer make certain | no | no |
| `NOT_OPEN` | Part two before part one is done | yes | no |
| `UNRECOGNISED` | A reply the program does not know; its wording is in `message` | yes | no |

A non-answer (empty, `None`, `"None"`) and a part-two answer equal to the part-one answer are refused with `SubmissionRejectedError` before any request. A failed connection or an error status raises `SubmissionRequestError` and records nothing; a dead token raises aocd's `DeadTokenError` as in the multi-user feature.

**Too soon.** When the site asks you to wait, the call waits that time plus one second through the `sleep` argument (`time.sleep` by default), logs one line (puzzle, part, seconds; never the answer), and submits again, as long as everything it has waited stays within the wait limit. Beyond the limit it raises `SubmissionTooSoonError` at once, before waiting, with `remaining` (what the site asked) and `limit`. A too-soon reply is never recorded as an attempt. The site's waits grow with repeated wrong answers (waits of 185 and 220 seconds were seen after several wrong answers in a row during the acceptance run), so the default limit of 120 seconds can refuse them; raise it for everyone with `set_default_wait_limit(seconds=...)` or for one account with `set_wait_limit(name=..., seconds=...)`.

**Last day.** On day 25 (up to 2024) or day 12 (from 2025), a correct part one checks the star count; with exactly one star missing, part two is submitted as `"done"` and the result carries it as `second_star`; with more missing, nothing more is sent and `stars_missing` says how many.

**Known residual.** aocd itself logs an answer at INFO when it reads one off a solved page (for example through `puzzle.answer_a`). `submit_answer` never does that, but keep the `aocd` logger above INFO when you share logs.

See [the quickstart](specs/003-site-interaction/quickstart.md) for the checks that prove it works.
