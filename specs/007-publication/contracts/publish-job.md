# Contract: the `publish` and `registry_probe` jobs and `tools/registry_check.py`

Covers FR-012 to FR-016.

## The CI jobs

```yaml
stages:
  - lint
  - test
  - publish

publish:
  stage: publish
  needs: ["lint", "test"]
  resource_group: publish
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE != "schedule"'
      when: manual
      allow_failure: true
  script:
    - uv build
    - python -m tools.registry_check --require-tip
    - UV_PUBLISH_USERNAME=gitlab-ci-token UV_PUBLISH_PASSWORD="$CI_JOB_TOKEN" uv publish --publish-url "$CI_API_V4_URL/projects/$CI_PROJECT_ID/packages/pypi" --allow-insecure-host "$CI_SERVER_FQDN" dist/*

registry_probe:
  stage: publish
  needs: ["lint", "test"]
  resource_group: publish
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE != "schedule"'
      when: manual
      allow_failure: true
  script:
    - python -m tools.registry_check --probe
```

(The exact text is fixed when the jobs are written, against what `/gl-ci lint` accepts. The structure of `lint` and `test` stays as it is.)

Behaviour:

- **Offered** only in a pipeline for the default branch that is not a scheduled one: `CI_COMMIT_BRANCH` is unset in merge request and tag pipelines, and the rule excludes schedules explicitly (a schedule on `main` would otherwise set it).
- **Never runs by itself** (`when: manual`) and **never blocks a merge** (`allow_failure: true`; "Pipelines must succeed" is unaffected).
- **Tied to the tested, current commit**: `needs: ["lint", "test"]` (the job is startable only after the lint and test jobs of that pipeline passed; `needs` bypasses stage order, so `lint` is listed explicitly), `--require-tip` (the check fails unless `CI_COMMIT_SHA` is the tip of the default branch, so an old pipeline cannot publish an old commit), and `resource_group: publish` (two runs cannot overlap). Requiring the `vX.Y.Z` tag on the commit is optional and not part of this feature.
- **Credential**: GitLab's own job credential (the one owner-chosen exception is the protected, masked CI variable `REGISTRY_CHECK_TOKEN` below, which the file only references), set on the `uv publish` line only (not in the file's `variables`); no token, password or user name other than `gitlab-ci-token` and a `$CI_JOB_TOKEN` or `$REGISTRY_CHECK_TOKEN` reference appears in the file; nothing is echoed. GitLab exports `CI_JOB_TOKEN` to every step of the job, so the protection is not that `uv build` cannot see it but that it is in no file or `variables` entry and that nothing prints it (the guard forbids `echo`, `env`, `printenv`, `set -x` and verbose flags in the script lines). Over a plain-http address the token travels unencrypted inside the local network (an accepted limit of this feature).
- **`allow_failure`**: because `publish` is `allow_failure: true`, a refused repeat shows as "passed with warnings"; the owner reads the job result (SC-006).
- **Partial upload**: the wheel and the sdist are separate uploads, and `uv publish` retries transient errors. If the second fails, the version is already listed and the registry check blocks a rerun; the recovery is manual: delete the uploaded file on GitLab's package registry page of the project, then start the job again (do not use `--check-url`).
- **Never overwrites**: the registry check runs before the upload; a version that is already listed stops the job with a failure before anything is sent, and `--check-url` is not used (it would turn a duplicate into a silent success).
- **Uploads** the wheel and the sdist built from the version in the project file.
- **Build**: `uv build` in the job needs the package index reachable (unlike the offline test builds); a build failure fails the job before the registry check and the upload.
- **`registry_probe`** is read-only: it lists the registry and reports whether the credential may do so; it never uploads. The owner starts it once on `main` before the release slice (task T039a) to learn early whether the job token may list packages.

## The registry check (`python -m tools.registry_check`)

```text
python -m tools.registry_check [--probe] [--require-tip] [--api-url URL] [--project-id ID] [--token-env NAME] [--pyproject FILE]
```

Defaults: the API base from `CI_API_V4_URL`, the project id from `CI_PROJECT_ID`, the token from the environment variable named by `--token-env` (default `CI_JOB_TOKEN`), the package name and version from `pyproject.toml` in the current folder. **Alternative credential**: if the environment variable `REGISTRY_CHECK_TOKEN` is set (an owner-created, protected, masked, read-only project token in the CI settings; the assistant never sees it; the CI file sets no value for it) it is used instead and sent as the header `PRIVATE-TOKEN`; otherwise the job token is sent as `JOB-TOKEN`. It sends `GET <api>/projects/<id>/packages?package_type=pypi&package_name=<name>&package_version=<version>&per_page=100`, follows the `X-Next-Page` header up to a fixed number of pages, and decides:

| Answer | Exit | Message (standard output or error) |
|--------|------|------------------------------------|
| 200 and no listed entry has both this package's normalised name and this exact version | 0 | `registry_check: <name> <version> is not in the registry` |
| 200 and a listed entry has both this package's normalised name and this exact version | 1 | `registry_check: <name> <version> is already in the registry; nothing was uploaded` |
| any other status, a redirect (3xx), a network error, a non-JSON body, a listed entry without a `name` or `version` field, more pages than the fixed limit, a missing variable | 1 | `registry_check: cannot check the registry (<status or reason>); nothing was uploaded` |
| `--require-tip` and `CI_COMMIT_SHA` is not the tip of `refs/heads/$CI_DEFAULT_BRANCH` (read with `git ls-remote` on `CI_REPOSITORY_URL`, which is never printed; the child's standard error is captured and discarded, the call has a timeout, and empty output counts as unreadable), or the tip cannot be read | 1 | `registry_check: this commit is not the tip of <branch>; nothing was uploaded` |
| `--probe` and the list is allowed (200, valid JSON) | 0 | `registry_check: list allowed (<n> packages)` |
| `--probe` and the list is refused or unusable | 1 | `registry_check: list not allowed or unusable (<status or reason>)` |
| a bad argument | 2 | usage text |

GitLab's `package_name` filter may match loosely, so the tool does not trust the filter: it compares the PEP 503-normalised name and the exact version of **each** listed entry itself. The tool counts an entry as listed whatever `status` the API returns (a package that the API hides, such as one pending destruction, cannot be seen: an owner check), uses a bare `urllib.request.OpenerDirector` with `HTTPHandler`, `HTTPSHandler` and `HTTPErrorProcessor` added by hand (`build_opener()` always installs a redirect handler; a redirect is "cannot check" and the token header is never re-sent to another address), and reports an exception by its status or class name only, never by its text. The tool is standard library only, never writes a file, never prints a token, a header or the repository URL, and fails closed.

## Tests

- `tests/tools/registry_check`: unit tests for the decision table, `--probe`, `--require-tip` (a local path as the remote: tip equal, tip different, remote unreadable) and argument handling; integration tests against a loopback `pytest-httpserver` for found, not found, 401, 403, 404, 500, a non-JSON body, an empty list, a different version of the same package, a different package with a similar name and the same version (exit 0), a response with several entries of which one matches, an entry without a `name` or `version` field, a second page, a 302 to a second loopback server that must see no token, and a refused connection; the `JOB-TOKEN` header by default and the `PRIVATE-TOKEN` header (and no other credential header) when `REGISTRY_CHECK_TOKEN` is set; every output is scanned for the token text and for the repository URL; a fake `git` that prints the URL on standard error must not leak it; an autouse fixture clears every `CI_*` variable and `REGISTRY_CHECK_TOKEN` so that a real job's environment cannot change a test, and values are passed explicitly.
- `tests/repository/unit/test_ci_publish_job.py`: a small reader of the CI file checks that `publish` and `registry_probe` exist in stage `publish`, are manual with `allow_failure: true`, have `needs: ["lint", "test"]` and `resource_group: publish`, and have exactly the condition `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE != "schedule"` (no tag or merge request condition); that their script lines equal the expected lines kept in the test (a change is deliberate); that no line contains `echo`, `env`, `printenv`, `set -x` or a verbose flag in those script lines; and the credential rule: a *credential-like assignment* is any `KEY: value` or `KEY=value` whose key matches `pass|token|secret|user` (case-insensitive), and it is allowed only when its value is `gitlab-ci-token` or a reference `$CI_JOB_TOKEN` or `$REGISTRY_CHECK_TOKEN` (never a literal), with three positive and three negative fixtures for the predicate; there is no `variables` entry for a credential; and the structure of the rest is unchanged: the top-level keys are exactly `stages`, `variables`, `default`, `lint`, `test`, `publish` and `registry_probe`, `publish` and `registry_probe` are the only jobs with `when: manual`, and `lint` and `test` keep their stages and have no `rules`, `only`, `except` or `when`. `echo`, `env`, `printenv` and `set -x` are matched as whole words and the credential predicate strips quotes (`"$CI_JOB_TOKEN"`), with fixtures for each; no `variables:` entry sets `REGISTRY_CHECK_TOKEN`. A scratch mutation run proves each check can fail.
- `/gl-ci lint` (owner command, read-only) confirms GitLab accepts the file; the CI file is also covered by the token-scan checks of the final gates.

## Owner checks (recorded only from the owner's report)

- **Before the release slice (T039a)**: start `registry_probe` on `main`; the job token may list packages in this project. If it may not, the owner creates a read-only project token, stores it as the CI variable `REGISTRY_CHECK_TOKEN` marked **protected** and masked, and starts the probe again.
- **At the first real run (T049)**: the job token may upload; the plain-http address works with `--allow-insecure-host`; GitLab accepts the wheel's Metadata 2.4, the README (about 22 KB) as the long description and the author headers (a fallback is to shorten the README or drop `readme`); the registry route of the README (`--index gitlab=…` with `UV_INDEX_GITLAB_*`) installs the package; the registry itself also refuses a repeated upload of the same version (a belt-and-braces check, not relied on); a package that the API hides (pending destruction) cannot block or hide a re-upload; the job log shows no credential.
