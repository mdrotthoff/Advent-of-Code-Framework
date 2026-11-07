---
name: "gl-branch"
description: "Create the next branch named <feature#>-<NNN>-<descriptive-name> from an up-to-date main."
argument-hint: "[--develop] [--feature N] <descriptive-name>"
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

Read `.claude/gitlab-skill-rules.md` first and follow it. This skill creates a local branch only;
it never pushes.

## Naming rule (constitution Principle VII)

`<feature#>-<NNN>-<descriptive-name>`, both numbers zero-padded to 3 digits.

- Work before any feature starts is feature `000`.
- `NNN` increments for each branch created within or after a feature.
- A branch that develops a feature itself (`--develop`) always uses `NNN` = `000`.

## Steps

1. Parse the arguments: optional `--develop`, optional `--feature N`, and a descriptive name.
   If the name is missing, ask for it.
2. Stop if the working tree is dirty (`git status --porcelain` is not empty) unless the user says
   to carry the changes onto the new branch.
3. Run `git fetch origin` (never with `--prune`).
4. Compute the branch name with this snippet (set `NAME`, `DEVELOP` (0/1), `FEATURE_ARG`):

```bash
names=$(git branch -a --format='%(refname:short)' | sed 's#^origin/##' | sort -u)
slug=$(printf '%s' "$NAME" | tr '[:upper:]' '[:lower:]' \
  | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//')
highest=$(printf '%s\n' "$names" | sed -nE 's/^([0-9]{3})-[0-9]{3}-.*/\1/p' | sort | tail -1)
highest=${highest:-000}
if [ "$DEVELOP" = 1 ]; then
  feature=${FEATURE_ARG:+$(printf '%03d' "$((10#$FEATURE_ARG))")}
  feature=${feature:-$(printf '%03d' "$((10#$highest + 1))")}
  if printf '%s\n' "$names" | grep -Eq "^${feature}-[0-9]{3}-"; then
    echo "feature $feature already has branches" >&2; exit 1
  fi
  nnn=000
else
  feature=${FEATURE_ARG:+$(printf '%03d' "$((10#$FEATURE_ARG))")}
  feature=${feature:-$highest}
  last=$(printf '%s\n' "$names" | sed -nE "s/^${feature}-([0-9]{3})-.*/\1/p" | sort | tail -1)
  last=${last:-000}
  nnn=$(printf '%03d' "$((10#$last + 1))")
fi
printf '%s-%s-%s\n' "$feature" "$nnn" "$slug"
```

5. Base: up-to-date `main` unless the user names another base (for example a stacked branch).
   For `main`, use `git switch main && git pull --ff-only` first.
6. Present the computed branch name and base for approval, then run
   `git switch -c <branch>` and print the name. Do not push.
