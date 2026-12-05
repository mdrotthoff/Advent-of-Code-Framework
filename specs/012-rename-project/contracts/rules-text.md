# Contract: the rule texts

Covers FR-015, FR-016, SC-007. Tests read the files and require these statements (the exact wording may be improved in the slice, the statements may not be dropped).

## Constitution 3.2.0

Only the publishing bullet of the Additional Constraints and the version line change. The bullet says: the distribution is built explicitly, locally or by the manual CI job; it MAY be published, by that job and only after the history audit passes with no unaccepted finding, to the project's own GitLab package registry; a second git remote on GitHub MAY receive the code and the tags by an approved, hand-run, never forced push, only after the audit passes on the pushed commit; publishing a distribution to any registry other than the project's own GitLab package registry requires its own amendment. Version line: 3.2.0, Last Amended 2026-12-xx (the date of the amendment).

## CLAUDE.md

- The `Remote:` line shows the new GitLab address.
- The rule "Nothing leaves `gitlab.rotthoff.home`" is replaced: only the code and tags go to the public GitHub repository, by a hand-run, approved, never forced push after the audit passed; distributions go only to the project's own GitLab package registry; GitLab stays the only place where changes are made.
- The Tooling "Publishing" entry names the mirror push and points to the working agreements.

## docs/working-agreements.md section 7

The flow gains: after the merge and the audit, the mirror push of `main` and the new tags (steps, never-list and the check afterwards as in the mirror-push contract), then the tag, the manual `publish` job and the install check; TODO-011 and TODO-012 are recorded as done by feature 012.

## .claude/gitlab-skill-rules.md

Rule 1 names the new GitLab address and project number; a new rule says: `origin` is the only target of every `gl-*` skill; a push to `github` is not a skill action and is its own approved action (the procedure in the working agreements); the other rules (approval first, branches retained, no setting changes) apply to it unchanged.
