---
name: "gl-mr"
description: "Check, push, and open a merge request for the current branch after the user approves the text."
argument-hint: "[--target BRANCH] [--draft] [--dry-run]"
compatibility: "Requires git, glab, uv, and ruff/pyrefly on PATH"
metadata:
  author: "project"
user-invocable: true
disable-model-invocation: true
---

## User Input

```text
$ARGUMENTS
```

Read `.claude/gitlab-skill-rules.md` first and follow it.

## Steps

1. Pre-checks. Stop and report on the first failure:
   - The current branch is not `main` and matches `^[0-9]{3}-[0-9]{3}-[a-z0-9-]+$`.
   - The working tree is clean.
   - The branch is ahead of the target (`git rev-list --count <target>..HEAD` > 0). The target is
     `main` unless `--target` is given.
   - `ruff check .`, `ruff format --check .`, `pyrefly check`, and `uv run pytest` all pass.
   - Warn (do not block) if the branch is stacked on an unmerged branch: compare
     `git branch -r --merged origin/main` with the branches reachable from `HEAD`.
2. Draft the merge request from `git log --oneline <target>..HEAD`:
   - Title: one line, imperative, under 72 characters.
   - Description: `## Summary` bullets, `## Test plan` checklist with the real results from step 1,
     the list of commit hashes, and the footer
     `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
3. Present for approval (rule 2): the title, the description, the target branch, and these exact
   commands:
   - `git push -u origin <branch>`
   - `glab mr create --source-branch <branch> --target-branch <target> --title "<title>"
     --description "<description>" --yes` (add `--draft` only if requested)
   Never add `--remove-source-branch`, `--squash-before-merge`, or any auto-merge flag.
4. With `--dry-run`, stop after presenting; run nothing.
5. After an explicit yes, run exactly the approved commands and print the MR URL. Merging is done
   by the user in the GitLab web UI; do not merge.
