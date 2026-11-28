# Contract: Python API of `framework.cache`

> Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history.

Library functions only; no command line (constitution I). Parameters are keyword-only. Types are
illustrative; the signatures are what the tests pin. Related: [layout.md](layout.md),
[data-model.md](data-model.md).

## Layout (`framework.cache.layout`)

- `CacheLayout(*, root: Path, account_id: str)` (frozen, keyword-only). Raises `InvalidAccountIdError` for an
  id that is not ASCII digits only (it uses the account-id pattern of `framework.users.store`).
- `validate_puzzle_date(*, year, day) -> tuple[int, int]`: the year is checked first; raises
  `InvalidPuzzleDateError`. Used by the layout, the shared-path helpers, and `CachedPuzzle`.
- `CacheLayout.for_puzzle(*, year: int, day: int) -> PuzzlePaths`. Raises `InvalidPuzzleDateError` for a year
  below 2015 or not an `int`, a day outside 1 to 25 or not an `int`, or a `bool`. Pure: it performs no
  I/O and creates nothing.
- `PuzzlePaths` (frozen): `year_dir`, `input`, `answer_a`, `answer_b`, `submit_result`, `solved_page_1`,
  `solved_page_2`, `initial_page_staging`, `shared_initial_page`, `shared_examples`.
- `shared_initial_page_path(*, root, year, day)` and `shared_examples_path(*, root, year, day)` for code that
  has no account.

## `CachedPuzzle` (`framework.cache.puzzle`)

A subclass of `aocd.models.Puzzle`; callers normally get it from `AocUser.puzzle(year=, day=)` (signature
unchanged, FR-013) and use it exactly as an aocd `Puzzle`.

- `CachedPuzzle(*, year, day, user, layout)`: validates year and day, creates the account folder and its year
  folder owner-only, tightening an existing looser one and leaving the data folder itself alone (raising
  `CacheDirectoryError` if it cannot), reassigns the aocd path attributes (R-01), and discards empty or non-text private files
  (R-08).
- Inherited and unchanged: `input_data`, `answer_a`, `answer_b`, `submit`, `title`, `easter_eggs`, and the
  rest of the aocd surface. Throttling and submission behaviour are not changed (feature 003).
- `examples -> list[Example]` (`_get_examples` is introduced in the isolation slice with no real inputs passed to the parser, and extended with the shared example data in the sharing slice): the shared example data, rebuilt as aocd `Example` tuples (R-05). Fetches
  and extracts only for parts not stored yet; makes no request when a usable page is cached; no real input
  of any account is passed to a parser.
- `refresh_initial_page() -> None`: re-fetches the initial page and replaces the shared copy. Raises
  `InitialPageUnavailableError` when this account has already solved part one (the site then shows a solved
  page), leaving the shared copy untouched.
- `refresh_examples(*, parser_name="reference") -> list[Example]`: first requests the account's current puzzle page (one authenticated
  request, so a part solved on the website is saved as a solved page), then re-extracts from this account's
  best sanitised page and replaces the stored parts it supplies; other parts stay. If the request fails the
  stored data is unchanged.
- Private overrides (documented here because tests and the version pin guard them, R-03): `_get_prose`,
  `_request_puzzle_page` (publish step only), `_get_examples` (a full replacement, as is `_get_prose`).
  aocd's own writes into the account's folders are made atomic and owner-only by the `PrivatePath`
  objects assigned to the path attributes, not by overriding its writer methods.

## Shared helpers

- `framework.cache.pages.clean_initial_page(*, html: str, year: int, day: int) -> str` and
  `sanitise_solved_page(*, html: str, year: int, day: int) -> str` (pure). Both raise
  `PageNotRecognisedError(year, day)` when `aocd.examples.Page.from_raw` cannot read the page (including
  a page with no `<title>`, which aocd reports as a bare `AttributeError`), when the page's own title
  names another puzzle, or when it has no or more than two articles. The gateway therefore also exports
  `ExampleParserError`.
- `framework.cache.examples`: `read_shared_examples(*, path) -> SharedExamples | None` (None for missing or
  damaged, including an unknown part key), `from_examples(*, examples) -> SharedExamples` (splits parser
  output by part), `merge_parts(*, stored, extracted) -> SharedExamples` (adds missing parts only),
  `replace_parts(*, stored, extracted) -> SharedExamples` (for refresh), `to_examples(*, data) ->
  list[Example]`, `write_shared_examples(*, root, path, data) -> None` (atomic, owner-only, every folder below `root` owner-only).
- `framework.private_files` (moved from feature 001): `ensure_private_dir(*, path)`, `ensure_private_tree(*, root, path)`,
  `write_private_atomic(*, path, text)`, `fsync_directory(*, path)`, `PRIVATE_DIR_MODE`, `PRIVATE_FILE_MODE`,
  and `PrivatePath(Path)`, whose `write_text(...)` is `write_private_atomic` (assigned to the aocd path
  attributes).

## Errors (`framework.cache.errors`)

All derive from `CacheError`, which is a `UserError` (so the keyword arguments are kept and pickling works
the same way as in feature 001). Messages state the cause and the fix, quote no page text and no token (an
account id longer than 24 characters is shown cut to 24 plus `...`), and survive pickling.

| Error | Raised when |
|-------|-------------|
| `InvalidPuzzleDateError` | Year or day outside the valid range or not an integer |
| `InvalidAccountIdError` | The account id is not digits only |
| `CacheDirectoryError` | A cache folder cannot be created (permissions, full disk); the message names the folder and the fix, nothing partial is left |
| `PageNotRecognisedError` | A page cannot be parsed into title and articles |
| `InitialPageUnavailableError` | Refreshing the initial page with an account that already solved part one |

Logging: damaged or discarded items are reported with `logging` at WARNING, naming the file and never its
contents; the token redaction filter of feature 001 stays attached to the aocd loggers.

## Behaviour guarantees (all asserted by tests)

1. No path used by a `CachedPuzzle` lies outside `DATA/<account id>/<year>/`, `DATA/prose/<year>/`, or
   `DATA/examples/<year>/`.
2. No file of another account is ever opened for a `CachedPuzzle`, and no page request is made when a usable
   cached page exists.
3. Shared files never contain text that came from a private page beyond the cleaned articles and the
   extracted example data.
4. Every cache write is all-or-nothing and owner-only.
