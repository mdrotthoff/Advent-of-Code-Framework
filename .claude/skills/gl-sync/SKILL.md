---
name: "gl-sync"
description: "Fast-forward local main after a merge request is merged, without deleting any branch."
argument-hint: ""
compatibility: "Requires git and a configured origin remote"
metadata:
  author: "project"
user-invocable: true
disable-model-invocation: true
---

## User Input

```text
$ARGUMENTS
```

Read `.claude/gitlab-skill-rules.md` first and follow it. This skill changes only local `main`.

## Steps

1. Record the current branch (`git branch --show-current`).
2. Stop if the working tree is dirty (`git status --porcelain` is not empty) and tell the user.
3. `git fetch origin` (never with `--prune`).
4. `git switch main` then `git pull --ff-only`. If the fast-forward fails, stop and report; never
   merge, rebase, or reset `main`.
5. Report the new commits (`git log --oneline <old-main>..main`) and confirm `main` matches
   `origin/main`.
6. List local branches already merged into `main` with `git branch --merged main`. This is
   information only. Never delete any of them; old branches are retained (constitution
   Principle VII).
7. Ask whether to switch back to the branch recorded in step 1 (it is not automatic).
