# Contract: the project site and release 0.5.0

Covers FR-012, FR-013, FR-014, SC-006.

## pyproject.toml after the move

| Entry | Value |
|-------|-------|
| Homepage | the GitHub repository address |
| Repository | the GitHub repository address |
| Changelog | the repository address plus the blob view of `CHANGELOG.md` on the default branch |
| Issues | the repository address plus `/issues` |

The author and the other metadata fields do not change. The README states the same repository address in its project-address sentence and its Git install route (which then installs a tagged version from the public GitHub repository and needs no credentials; the "needs read access" sentence and its test assertion change with it); its registry install route keeps the GitLab package registry address.

## Tests

`tests/repository/unit/test_package_metadata.py` and the metadata test of `tests/repository/integration/test_build_contents.py` expect the GitHub forms (read from the project file, so they do not hard-code the account); the address test of [address-agreement.md](address-agreement.md) checks the site group. The private-term rule stays: the account name appears only in the author and project-URL fields and in the README body, which the audit data file already accepts.

## Release

In the close-out merge request: a summary file for `tools/release.py` (what a package reader sees: the project site now points to GitHub; the install route and the package are unchanged), the dry run, then `--apply` after the owner approves the text: `_about.py`, `pyproject.toml`, `uv.lock` and `CHANGELOG.md` agree on 0.5.0 (guards V1 and V2). Versions 0.3.0 and 0.4.0 stay in the registry unchanged.
