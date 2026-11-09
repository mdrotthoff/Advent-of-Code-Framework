# Data Model: Page Caching

Entities from the spec and where they live. All files are under the gitignored `aoc-data/` folder
(`DATA` below). Layout details and file formats: [contracts/layout.md](contracts/layout.md).

## CacheLayout (pure, no I/O)

| Field | Type | Rule |
|-------|------|------|
| `root` | `Path` | The `aoc-data` folder (as configured by `configure_aocd`) |
| `account_id` | `str` | Digits only (`[0-9]+`); anything else is rejected, so a path can never leave `root` |

`CacheLayout.for_puzzle(year, day)` returns a frozen **PuzzlePaths** value with these paths (all derived,
nothing is stored):

| Attribute | Path | Scope |
|-----------|------|-------|
| `year_dir` | `DATA/<account id>/<year>/` | private |
| `input` | `year_dir/<year>_<DD>_input.txt` | private |
| `answer_a`, `answer_b` | `year_dir/<year>_<DD>a_answer.txt`, `...b_answer.txt` | private |
| `submit_result` | `year_dir/<year>_<DD>_post.json` | private |
| `solved_page_1`, `solved_page_2` | `year_dir/<year>_<DD>_prose.1.html`, `...2.html` | private (raw page, contains the account's answers) |
| `initial_page_staging` | `year_dir/<year>_<DD>_prose.0.html` | private, exists only while publishing |
| `shared_initial_page` | `DATA/prose/<year>/<year>_<DD>_prose.0.html` | shared (cleaned) |
| `shared_examples` | `DATA/examples/<year>/<year>_<DD>_examples.json` | shared (data only) |

`DD` is the day as two digits. **Validation**: `year` is an `int` (not `bool`) >= 2015; `day` is an `int`
from 1 to 25; otherwise `InvalidPuzzleDateError` before any file or folder is touched (FR-017).

## Account cache (per account and year)

The set of private files above for one account and year. Lifecycle of a puzzle day: absent -> input and
pages saved as aocd fetches them -> answers saved on solving -> solved pages saved when the site shows
parts as complete. Nothing is removed or refreshed automatically (FR-009); empty or non-text private files
are removed when the puzzle is built so aocd fetches them again (FR-016).

## Shared initial page

Cleaned, valid HTML document: `<title>Day N - Advent of Code YYYY</title>` and `<main>` containing the page's
`<article>` elements, with every "Your puzzle answer was ..." paragraph removed. Contains no header,
footer, display name, or account id. Created once, from the first account's initial page; replaced only by
`refresh_initial_page()`.

## Shared example data

JSON, one file per puzzle:

```json
{
  "version": 1,
  "parts": {
    "a": [{"input_data": "<example input text>", "answer": "<expected answer or null>"}],
    "b": [{"input_data": "<example input text>", "answer": "<expected answer or null>"}]
  }
}
```

Keys `a` and `b` are each optional. State per part: **not stored** -> **stored** (added from a later page,
or replaced by an explicit refresh). A stored part is never replaced by an ordinary request (FR-005,
clarification 2). Rebuilt for callers as `aocd.examples.Example(input_data, answer_a, answer_b)` tuples
(entries with the same `input_data` are joined; `extra` is not kept). Contains no page text, real input,
answer of any account, display name, account id, or token (FR-006).

## Relationships

- One account (feature 001) maps to one `<account id>` folder; its years are subfolders.
- A puzzle (year, day) has up to six private files per account, at most one shared initial page and at most
  one shared example file for everyone.
- `AocUser.data_dir` (feature 001) stays `DATA/<account id>`; removing a user with its data removes that
  folder and so every year folder (FR-019); the shared folders are not touched.
- An account change for a user (explicit `allow_owner_change`) changes the `<account id>` used; the previous
  account's folder is left untouched (FR-012).

## Coverage of the spec

| Requirement | Where it is realised |
|-------------|----------------------|
| FR-001 to FR-003 | `CacheLayout`, `CachedPuzzle` path reassignment (R-01, R-02) |
| FR-004 | Shared initial page, staging and cleaning (R-04) |
| FR-005 to FR-007 | Shared example data, per-part merge (R-05) |
| FR-008 | `_get_prose` override, guard tests (R-03) |
| FR-009, FR-010, FR-011 | No expiry code; refresh methods (R-09); only puzzle pages are cached |
| FR-012, FR-013 | `AocUser.puzzle()` unchanged signature; account id keyed folders |
| FR-014 | Old flat files are never referenced by the new layout |
| FR-015, FR-016 | `private_files` helpers, permission tightening, damaged-item handling (R-06, R-08) |
| FR-017, FR-018 | Layout validation; no token handling in the cache code, tested by scanning written files |
| FR-019 | Unchanged `remove_user(purge_data=True)` on the account folder |
| FR-020 | Offline fake site (R-10); throttling and submission untouched |
| FR-021 | Cleaned page built by serialising parsed tags into a fixed template (R-04); `assert_valid_html` in tests (R-10) |
