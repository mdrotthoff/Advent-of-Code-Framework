# Contract: the mirror push to GitHub

Covers FR-006 to FR-011, SC-003 to SC-005. A procedure, not a script. Every run is approved by the owner with the exact text first; the assistant runs it only on that approval, or the owner runs it in their own terminal.

## Preconditions (all must hold, in this order)

1. The owner has created the public GitHub repository and given its address; the `github` remote exists (`git remote add github <address>`, approved).
2. `git fetch origin --tags` has been run (never with `--prune`), so every branch and tag of GitLab is in the clone, and `main` equals `origin/main`.
3. The history audit (`uv run python -m tools.history_audit`) exits 0 on `main`; the `audited HEAD` line is recorded and equals the tip of `main` (`git rev-parse --short=12 main`). The audit is run after the fetch of step 2, so it scans every ref that will be pushed.
4. The owner's credentials come from their own environment (an SSH agent or a credential helper); no token, password or user name appears in a command, a file or a log.

## First push (every branch and tag that GitLab has)

Branches: list the branch names that GitLab has now with `git ls-remote --heads origin`, then for each name `<name>` in that list `git push github refs/remotes/origin/<name>:refs/heads/<name>`; a stale remote-tracking ref of a branch that no longer exists on GitLab is never pushed (the project never runs `fetch --prune`). Tags: list the tags that GitLab has with `git ls-remote --tags origin` (skip the peeled `^{}` lines), then for each tag name `git push github refs/tags/<tag>:refs/tags/<tag>`; a tag that exists only in the local clone is never pushed. The list of branch names is printed to the owner before the push.

## Later pushes

After a merge and `/gl-sync`, with the preconditions repeated: `git push github refs/remotes/origin/main:refs/heads/main` and each new tag (`git push github refs/tags/<tag>:refs/tags/<tag>`); a new tag is a tag that `git ls-remote --tags origin` lists and `git ls-remote --tags github` does not. Another branch only when the owner asks.

## Never

`--force`, `--force-with-lease`, a refspec that begins with `+`, an empty source (which deletes), `--delete`, `--mirror`, `--prune`, `--all`, `--follow-tags` with unaudited tags, or any push to `origin` from this procedure. A refusal (non-fast-forward, protection, missing permission) is reported and the push is re-planned; nothing is forced.

## After a push

`git ls-remote github refs/heads/main` equals `git rev-parse origin/main`, every tag listed by `git ls-remote --tags github` also exists on `origin`, and after a first push every tag of `origin` is on `github`. The owner reports the result; it is recorded from the report.

## Recovery

A failed push leaves GitLab unchanged. A wrong push (for example a branch that should not be public) is a GitHub-side decision for the owner; the assistant never deletes a ref and never changes a GitHub setting.
