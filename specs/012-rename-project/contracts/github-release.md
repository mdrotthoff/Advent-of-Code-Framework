# Contract: the release files on a GitHub Release

Covers FR-021 to FR-025, SC-009, SC-010. A tool plus one approved command per version; nothing runs on GitHub Actions.

## Inputs

- The version `X.Y.Z`: published by the manual `publish` job, its install check passed, its lightweight tag `vX.Y.Z` on `origin` and pushed to `github` by the mirror push.
- The registry's simple index address (the one the README's registry route gives; passed as an argument, never written into the tool).
- The GitHub owner and repository, read at run time from the `Repository` address of `pyproject.toml`.

## `uv run python -m tools.release_files prepare --version X.Y.Z --index URL [--out DIR]`

1. Reads the simple index page of the package; picks the links of version `X.Y.Z`: exactly one wheel (`.whl`) and one source distribution (`.tar.gz`), each with a `#sha256=` value. Anything else stops the tool.
2. Downloads both to `DIR` (default `local/release-files/X.Y.Z/`, git-ignored) and checks each sha256 against the index.
3. Checks that the wheel's `METADATA` names version `X.Y.Z`.
4. Checks with `git ls-remote --tags origin vX.Y.Z` that the tag exists.
5. Writes `notes.md`: the body of the `## [X.Y.Z]` entry of `CHANGELOG.md` (stops if there is none).
6. Prints the upload command and runs nothing:
   `gh release create vX.Y.Z --repo OWNER/REPO --verify-tag --title vX.Y.Z --notes-file DIR/notes.md DIR/<wheel> DIR/<sdist>`

## The upload

The command above, shown to the owner and approved first, run by the assistant with the owner's logged-in `gh` or by the owner. Never: `--clobber`, `gh release delete`, `gh release delete-asset`, `gh release upload` onto an existing release, a missing `--verify-tag`, a tag created on GitHub, a workflow or Action.

## `uv run python -m tools.release_files verify --version X.Y.Z [--out DIR]`

Reads `https://api.github.com/repos/OWNER/REPO/releases/tags/vX.Y.Z` without credentials, downloads each asset and checks: exactly two assets, the same names and the same sha256 as the files in `DIR`. Exit 0 when they match, 1 otherwise.

## Output and errors

Exit status 0 on success, 1 on a refusal or mismatch (one line names it), 2 on a bad argument. No header, token or credential is ever read or printed; the registry and GitHub are read anonymously.

## Recovery

A refused upload leaves GitHub unchanged; it is reported and re-planned. A wrong release or asset is the owner's decision on GitHub; the assistant never deletes or replaces one.
