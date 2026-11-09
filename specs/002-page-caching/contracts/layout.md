# Contract: Cache Layout and File Formats

```text
aoc-data/                                 mode 0700
├── tokens.json  users.json  .tokens.lock           (feature 001, unchanged)
├── prose/<year>/<year>_<DD>_prose.0.html           shared: cleaned initial page
├── examples/<year>/<year>_<DD>_examples.json       shared: example data only
└── <account id>/<year>/                            private to the account, mode 0700
    ├── <year>_<DD>_input.txt
    ├── <year>_<DD>a_answer.txt
    ├── <year>_<DD>b_answer.txt
    ├── <year>_<DD>_post.json
    ├── <year>_<DD>_prose.1.html                    raw page, part one solved
    ├── <year>_<DD>_prose.2.html                    raw page, both parts solved
    └── <year>_<DD>_prose.0.html                    staging only, deleted after publishing
```

- `<year>` is four digits (2015 or later), `<DD>` the day with two digits (01 to 25), `<account id>` digits
  only.
- Every folder is created owner-only (0700) and every file written owner-only (0600) by this feature's
  code; shared and JSON files are written all-or-nothing (temporary file, flush, rename, folder sync), and
  private files written by aocd are written all-or-nothing and owner-only through the same helper.
- Files from the old flat layout of feature 001 (`aoc-data/<account id>/<year>_<DD>_*`) are ignored: never
  read, moved, or deleted.
- Nothing in this tree contains a token, cookie, or session value, in a file or in a path.

## Shared initial page (`..._prose.0.html`)

A complete HTML document of the form

```html
<!DOCTYPE html>
<html lang="en-us"><head><meta charset="utf-8"/><title>Day N - Advent of Code YYYY</title></head>
<body><main><article class="day-desc">...</article></main></body></html>
```

holding the page's articles only. No header, footer, sidebar, form, display name, star count, account id, or
"Your puzzle answer was" paragraph. It is a valid HTML5 document: balanced elements, quoted attributes, UTF-8
declared (FR-021).

## Shared example data (`..._examples.json`)

```json
{
  "version": 1,
  "parts": {
    "a": [{"input_data": "...", "answer": "..."}],
    "b": [{"input_data": "...", "answer": null}]
  }
}
```

- `version` is the integer 1; any other value, a missing `parts`, a non-object, a non-list part, or an entry
  without a string `input_data`, or a part key other than `a` and `b`, makes the whole file count as damaged (treated as missing, never trusted).
- `a` and `b` are optional; an absent key means "not stored yet". `answer` is a string or `null`.
- Written with sorted keys and a trailing newline for stable diffs; never contains page text, the real
  input or answer of any account, an account id, a display name, or a token.
