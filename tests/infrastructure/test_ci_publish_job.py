"""Unit tests: the CI file keeps the publish jobs manual, guarded and secret-free.

The contract is ``specs/007-publication/contracts/publish-job.md``; this file keeps only
what it compares. The CI file is read as text by the small reader of ``ci_reader.py``.
"""

import re
lazy from pathlib import Path
lazy from types import ModuleType

import pytest

from tools import session_snapshot

EXPECTED_KEYS = [
    "image",
    "stages",
    "variables",
    "default",
    "lint",
    "test",
    "publish",
    "registry_probe",
    "image_pull_check",
]
CONDITION = (
    '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE != "schedule"'
)
PUBLISH_SCRIPT = [
    "uv build",
    "python -m tools.registry_check --require-tip",
    (
        'UV_PUBLISH_USERNAME=gitlab-ci-token UV_PUBLISH_PASSWORD="$CI_JOB_TOKEN" '
        "uv publish "
        '--publish-url "$CI_API_V4_URL/projects/$CI_PROJECT_ID/packages/pypi" '
        '--allow-insecure-host "$CI_SERVER_FQDN" dist/*'
    ),
]
PROBE_SCRIPT = ["python -m tools.registry_check --probe"]
PUBLISH_JOBS = {"publish": PUBLISH_SCRIPT, "registry_probe": PROBE_SCRIPT}
FORBIDDEN_WORDS = ("echo", "env", "printenv")
FORBIDDEN_TEXT = ("set -x", "--check-url", "--verbose", " -v ")


def read_ci(*, root: Path) -> str:
    """Return the text of the CI file under ``root``."""
    return (root / ".gitlab-ci.yml").read_text(encoding="utf-8")


@pytest.fixture
def ci_text(repository_root: Path) -> str:
    """Return the text of the CI file."""
    return read_ci(root=repository_root)


@pytest.mark.infrastructure
def test_the_top_level_keys_are_exactly_the_expected_ones(
    ci_text: str, ci_reader: ModuleType
) -> None:
    """Show that the top level keys are exactly the expected ones."""
    # Act / Assert
    assert ci_reader.top_level_keys(text=ci_text) == EXPECTED_KEYS


@pytest.mark.infrastructure
def test_the_stages_end_with_publish(ci_text: str, ci_reader: ModuleType) -> None:
    """Show that the stages end with publish."""
    # Act
    stages = ci_reader.list_items(
        lines=["stages:", *ci_reader.block(text=ci_text, key="stages")], name="stages"
    )

    # Assert
    assert stages == ["lint", "test", "publish"]


@pytest.mark.infrastructure
@pytest.mark.parametrize("job", PUBLISH_JOBS)
def test_a_publish_job_is_manual_main_only_serialised_and_never_blocking(
    ci_text: str, ci_reader: ModuleType, job: str
) -> None:
    """Show that a publish job is manual main only serialised and never blocking."""
    # Arrange
    lines = ci_reader.block(text=ci_text, key=job)

    # Act / Assert
    assert ci_reader.scalar(lines=lines, name="stage") == "publish"
    assert ci_reader.scalar(lines=lines, name="when") == "manual"
    assert ci_reader.scalar(lines=lines, name="allow_failure") == "true"
    assert ci_reader.scalar(lines=lines, name="resource_group") == "publish"
    assert ci_reader.list_items(lines=lines, name="needs") == ["lint", "test"]
    assert ci_reader.scalar(lines=lines, name="if") == CONDITION
    rules = [line for line in lines if re.match(r"\s*-\s+if:", line)]
    assert len(rules) == 1
    text = "\n".join(lines)
    assert not re.search(r"merge_request|CI_COMMIT_TAG|\bonly:|\bexcept:|tags:", text)


@pytest.mark.infrastructure
@pytest.mark.parametrize(("job", "expected"), list(PUBLISH_JOBS.items()))
def test_the_script_of_a_publish_job_is_the_expected_one(
    ci_text: str, ci_reader: ModuleType, job: str, expected: list[str]
) -> None:
    """Show that the script of a publish job is the expected one."""
    # Arrange
    lines = ci_reader.block(text=ci_text, key=job)

    # Act / Assert
    assert ci_reader.list_items(lines=lines, name="script") == expected


@pytest.mark.infrastructure
@pytest.mark.parametrize("job", PUBLISH_JOBS)
def test_no_script_line_prints_or_overwrites_anything(
    ci_text: str, ci_reader: ModuleType, job: str
) -> None:
    """Show that no script line prints or overwrites anything."""
    # Arrange
    script = ci_reader.list_items(
        lines=ci_reader.block(text=ci_text, key=job), name="script"
    )

    # Act / Assert
    for line in script:
        for word in FORBIDDEN_WORDS:
            assert not re.search(rf"(?<![\w-]){word}(?![\w-])", line), line
        for text in FORBIDDEN_TEXT:
            assert text not in f" {line} ", line


@pytest.mark.infrastructure
def test_only_the_publish_and_image_check_jobs_are_manual(
    ci_text: str, ci_reader: ModuleType
) -> None:
    """Show that only the publish and image check jobs are manual."""
    # Act
    manual = [
        key
        for key in ci_reader.top_level_keys(text=ci_text)
        if ci_reader.scalar(lines=ci_reader.block(text=ci_text, key=key), name="when")
        == "manual"
    ]

    # Assert
    assert manual == ["publish", "registry_probe", "image_pull_check"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(("job", "stage"), [("lint", "lint"), ("test", "test")])
def test_lint_and_test_keep_their_stage_and_have_no_conditions(
    ci_text: str, ci_reader: ModuleType, job: str, stage: str
) -> None:
    """Show that lint and test keep their stage and have no conditions."""
    # Arrange
    lines = ci_reader.block(text=ci_text, key=job)

    # Act / Assert
    assert ci_reader.scalar(lines=lines, name="stage") == stage
    for name in ("rules", "only", "except", "when"):
        assert not any(re.match(rf"\s{{2}}{name}:", line) for line in lines)


@pytest.mark.infrastructure
def test_the_file_holds_no_literal_credential(
    ci_text: str, ci_reader: ModuleType
) -> None:
    """Show that the file holds no literal credential."""
    # Act / Assert
    assert ci_reader.credential_problems(text=ci_text) == []
    variables = ci_reader.block(text=ci_text, key="variables")
    assert not [line for line in variables if "TOKEN" in line or "PASS" in line.upper()]
    assert "REGISTRY_CHECK_TOKEN" not in "\n".join(variables)


@pytest.mark.infrastructure
def test_the_file_holds_no_token_like_text(ci_text: str) -> None:
    """Show that the file holds no token like text."""
    # Act / Assert
    assert session_snapshot.scan_text(ci_text) == []
