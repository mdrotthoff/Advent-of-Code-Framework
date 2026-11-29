# Contract: package metadata and archive contents

Covers FR-009 to FR-011 and SC-004.

## `pyproject.toml` fields added to `[project]`

```toml
readme = "README.md"
authors = [{ name = "David Rotthoff", email = "<the owner's address, written by the metadata task>" }]
keywords = ["advent-of-code", "aocd", "aoc", "puzzle", "cache", "multi-user"]
classifiers = [
    "Operating System :: POSIX",
    "Programming Language :: Python :: 3.15",
]

[project.urls]
Homepage = "http://gitlab.rotthoff.home/advent-of-code/advent-of-code"
Repository = "http://gitlab.rotthoff.home/advent-of-code/advent-of-code"
Changelog = "http://gitlab.rotthoff.home/advent-of-code/advent-of-code/-/blob/main/CHANGELOG.md"
Issues = "http://gitlab.rotthoff.home/advent-of-code/advent-of-code/-/issues"
```

`license = "MIT"` and `license-files = ["LICENSE"]` stay; there is no `License ::` classifier (research R-03). The author carries the owner's email address (owner decision of the review).

## What the built files must show

| Archive | Content |
|---------|---------|
| Wheel `METADATA` | Name, Version, Summary, Author and Author-email, Keywords, the two classifiers, `License-Expression: MIT`, `License-File: LICENSE`, the four `Project-URL` lines, the dependencies, `Requires-Python: >=3.15`, `Description-Content-Type: text/markdown` and the README as the description body |
| Wheel files | only `aoc_framework/**` and the `.dist-info` folder |
| Sdist `PKG-INFO` | the same metadata |
| Sdist files | `PKG-INFO`, `pyproject.toml`, `pyproject.toml.orig`, `LICENSE`, `README.md`, `src/aoc_framework/**`; nothing from `tools/`, `tests/`, `specs/`, `docs/`, `src/aoc/`, `src/utils/`, `coverage/`, `local/`, `aoc-data/`, `.specify/`, `.claude/`, `uv.lock`, `CHANGELOG.md` |

The package files (`aoc_framework/**` in the wheel, `src/aoc_framework/**` in the sdist) hold no token and none of the private terms (host name and short form, full name, user name); the metadata holds no token and may hold the private terms only in the `Author`, `Author-email`, `Project-URL` and README-body fields (an explicit field allow-list; an email address is allowed anywhere), checked by a test that scans every package file and the metadata of both archives. The README is the long description with its relative links (`docs/…`, `#anchors`), which are dead on a registry page; the README therefore states the project address in one sentence, and the dead links are accepted. The decision that `CHANGELOG.md` stays out of the sdist and is linked by address is stated in the docstring of the sdist test and in the working agreements. GitLab's acceptance of Metadata 2.4, of the README's size (about 22 KB) as the description and of the author headers is an owner check (fallback: shorten the README or drop `readme`).

## Tests

`tests/repository/unit/test_package_metadata.py` reads `pyproject.toml` (every field above, the author with a name and an email, no `License ::` classifier); `tests/repository/integration/test_build_contents.py` builds offline into a temporary folder (as today) and checks the table above in the real wheel and sdist; the sdist test that forbids `README.md` and the test `test_the_repository_readme_is_not_shipped_as_the_package_description` in `tests/repository/unit/test_project_file.py` (it asserts `readme` is *not* in the project table) are changed first (red): the latter becomes the opposite assertion, `readme == "README.md"`. README line 31 ("The wheel and the source distribution contain only the framework, its metadata and the licence") is updated to say the sdist also holds the README, and a text test checks it. The version tests and the guards V1 and V2 are unchanged.
