# Quickstart: Project Rename and GitHub Hosting

Validation scenarios and the owner's steps in order. Results of the owner-only steps are recorded only from the owner's report. Commands for the owner are PowerShell 7 on Linux.

## Developer checks (working folder: the repository root)

```bash
uv sync --locked
uv run pytest                              # coverage at least 90% over src and tools
uvx ruff@0.17.4 format --check .
ruff check .
pyrefly check
uv lock --check
uv run python -m tools.history_audit       # exit 0, no finding, no stale entry
```

## The owner's steps in order

1. **Rename the GitLab project** in the GitLab user interface: name `Advent-of-Code-Framework`, path `advent-of-code-framework`, same group. Report the new address. Check that the old address still redirects (`git ls-remote` on the old address still answers).
2. **Update `origin`** (the assistant shows the exact command; you approve): `git remote set-url origin <new address>`, then `git fetch origin` works.
3. **Rename the local directory** to `Advent-of-Code-Framework` (close this session first). Start a new session in the new folder; the assistant copies the Claude project memory and plan files from the old name to the new one (the old folder stays) and confirms what was copied; no credential is copied.
4. **Repository change C1** (rename in files), reviewed and merged as MR A. After it: `uv run pytest tests/repository/unit/test_project_addresses.py` passes and a search for the old project path in the tracked current files finds nothing. Then a fresh-clone check (outside the repository, no credential): `git clone <new address> /tmp/fresh-check; Set-Location /tmp/fresh-check; uv sync --locked; uv run pytest; Set-Location ~; Remove-Item -Recurse /tmp/fresh-check`; report the result.
5. **Repository change C2** (constitution 3.2.0 and the rules), merged as MR B.
6. **Create the public GitHub repository** `mdrotthoff/Advent-of-Code-Framework` (empty, no README or licence file added there) and give the assistant its address; set your credentials in your own environment (an SSH agent or a credential helper).
7. **Audit on `main`** after the merge and after `git fetch origin --tags` (never with `--prune`): `uv run python -m tools.history_audit` exits 0; record the `audited HEAD` line.
8. **Add the remote and push** (the exact commands are shown and approved first; see the mirror-push contract): `git remote add github <address>`, then the first push of every branch and tag that GitLab has. Check afterwards: `git ls-remote github refs/heads/main` equals the tip of `origin/main`; the tags match.
9. **Repository change C3** (the project site on GitHub and the close-out), merged as MR C; the release 0.5.0 is made with `tools/release.py`.
10. **After MR C**: audit on `main` (exit 0), create the tag `v0.5.0` (lightweight, no message) and push it to `origin`, audit again (exit 0), then the mirror push of `main` and the new tag, start the manual `publish` job, install 0.5.0 from the GitLab registry and import `aoc_framework`; the repeat run must fail at the registry check.

## Scenarios (what the tests and checks show)

- After step 4, changing one site address in the project file or the README without the other fails the address test; changing only `CLAUDE.md` or only the skill rules fails the remote-group check.
- After step 5, the constitution reads 3.2.0, differs from 3.1.0 only in the publishing bullet and the version line, and `CLAUDE.md` no longer says that nothing leaves GitLab.
- After step 8, the mirror push never forced or deleted anything; no token appears in the command or its output.
- After step 9, a build shows the GitHub addresses and version 0.5.0 in the wheel and sdist metadata; installing from the GitLab registry still works.

## Mutation run for the new checks (scratch, not committed)

A driver in the session scratchpad copies the repository, plants each defect in turn (one site address changed, the README sentence changed, the `Remote:` line changed, the old address added back, a rule statement dropped from the constitution or from `CLAUDE.md`, the mirror-push never-list shortened) and confirms the tests fail; a miss gets a test.
