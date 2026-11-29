# Quickstart: Publication Readiness

Validation scenarios for the feature. Results of the owner's real upload are recorded only from the owner's report.

## Developer checks (working folder: the repository root)

```bash
uv sync --locked
uv run pytest                              # coverage at least 90% over src and tools
uvx ruff@0.17.4 format --check .
ruff check .
pyrefly check
uv lock --check
```

## The history audit on a planted repository (what the tests do)

```bash
uv run pytest -m unit tests/tools/history_audit
uv run pytest -m integration tests/tools/history_audit
```

The integration tests build a temporary repository with one planted case of each kind (a secret added and later removed, a file on a side branch, a tag-only commit), and check the report lines, the exit statuses, the accepted entries, the stale entry and that the repository is unchanged.

## The real audit (owner command; read-only)

```bash
uv run python -m tools.history_audit               # expect exit status 1 the first time
echo $?                                            # 0 when every finding is accepted and none is stale
uv run python -m tools.history_audit > local/audit.txt; echo $?; tail -n 5 local/audit.txt   # the summary and coverage lines
uv run python -m tools.history_audit --allow-stale # for a clone that lacks refs: stale entries do not fail the run (never in a gate)
uv run python -m tools.history_audit --reveal-paths # your own terminal only: shows redacted paths so you can write exact-path entries
uv run python -m tools.history_audit --staged --message local/message.txt   # the gate before a commit: history plus the staged changes and the proposed message
```

Review each finding group with the assistant, add one accepted entry (kind, path, reason) at a time to `tools/history_audit.toml` (a wildcard only for a private term; the reason for puzzle material must say you read the file), and run again until the status is 0. Before every commit the gate runs with `--staged --message FILE`: it covers the history and the commit you are about to make (its staged changes and the proposed message), so a finding the commit would introduce is accepted, or the commit changed, before it exists; a token pattern in the message is a hard stop and the message is rewritten before committing. The report never shows text and shows a path that contains a private term or token as `<redacted path N>`, so reading it leaks nothing (use `--reveal-paths` in your own terminal when you must write the exact path).

## Package metadata

```bash
rm -rf dist && uv build
unzip -p dist/*.whl '*/METADATA' | sed -n 1,30p     # Author, Keywords, Classifier, Project-URL, README body
tar tzf dist/*.tar.gz | sed 's#^[^/]*/##' | grep -v '^src/'   # PKG-INFO, pyproject.toml(.orig), LICENSE, README.md
uv run pytest tests/repository -m "unit or integration"
```

## The CI file

```bash
uv run pytest tests/repository/unit/test_ci_publish_job.py
glab ci lint .gitlab-ci.yml          # or /gl-ci lint: GitLab accepts the file
```

## The registry check (what the tests do; no real registry)

```bash
uv run pytest tests/tools/registry_check
```

## The owner's early probe (after the publish-job slice is merged, before the release slice; owner-run, T039a)

1. In the GitLab pipeline for `main`, start the manual `registry_probe` job. It lists the registry only and never uploads.
2. Read its result: `list allowed` means the job token may list packages. `list not allowed or unusable` means the owner creates a masked, read-only project token, stores it as the CI variable `REGISTRY_CHECK_TOKEN` marked protected and masked (the assistant never sees it) and starts the probe again.
3. Report the result; it is recorded from your report. (The job token's permission to upload can only be proven by the real upload below.)

## The owner's publish and install check (after the close-out is merged; owner-run)

1. On `main` after the merge run `uv run python -m tools.history_audit`: the status must be 0 before anything is published (it covers the whole history, including the merge commits that GitLab generated, which no pre-merge gate could see; the pre-merge gates already audited every commit of this feature with `--staged`). A finding means publication waits for a new slice (a follow-up patch release by the same flow). Record the `audited HEAD` line.
2. Create the tag `v0.4.0` on `main` as a lightweight tag with no message (optional by the working agreements; the Git route needs it); its target must equal the audited HEAD.
3. In the GitLab pipeline for `main`, start the manual `publish` job. It needs the passed `test` job, builds, checks that this commit is the tip of `main` and that the version is not in the registry, and uploads.
4. In a fresh environment install version 0.4.0 from the registry (README install section, your own credentials in the environment) and run `python -c "import aoc_framework; print(aoc_framework.__version__)"`.
5. Start the job again: it must fail at the registry check and the published files stay as they were.
6. If a first run fails after the wheel but before the sdist is uploaded, the version is already listed and the registry check blocks every rerun: delete the uploaded file on the project's package registry page in GitLab, then start the job again.
7. Report the result, including whether the job log shows no credential, whether GitLab accepted the metadata (Metadata 2.4, the 22 KB README as the description, the author headers) and whether the README's registry route installed the package; it is recorded from your report.

## Mutation run for the new checks (scratch, not committed)

A driver in the session scratchpad (as for the snapshot and release scripts) copies the repository, plants each defect in turn (a rule dropped from the audit, a content line starting with `++` skipped, the combined-merge rule removed, the path redaction removed, the wildcard refusal removed, the message scan removed, the stale check removed, the over-limit check removed, the shallow-clone refusal removed, the `core.bigFileThreshold` pin dropped, the registry check failing open, the tip check removed, the probe made to upload, the CI condition widened, `needs` or `resource_group` removed, the job made automatic, a literal credential added, `lint` edited) and confirms the tests fail; a miss is fixed with a test.
