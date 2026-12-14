"""Unit tests: the small reader of the CI file, on made-up text."""

# Standard libraries
from types import ModuleType

# Third-party packages
import pytest

# Local application
# None

SAMPLE = """\
# a comment
stages:
  - lint
  - publish

variables:
  KEY: "value"

job_one:
  stage: lint
  needs: ["lint", 'test']
  script:
    - echo one
    - run "two"
  rules:
    - if: '$A == "b" && $C != "d"'
      when: manual

job_two:
  stage: publish
"""
MATRIX_SAMPLE = """\
job_three:
  stage: test
  parallel:
    matrix:
      - VERSION: ["1.0"]
        FOLDER: [one]
      - VERSION: ["2.0", "2.1"]
        FOLDER: ["two"]
  script:
    - run
"""


@pytest.mark.infrastructure
def test_the_top_level_keys_are_listed_in_order(ci_reader: ModuleType) -> None:
    """Show that the top level keys are listed in order."""
    # Act / Assert
    assert ci_reader.top_level_keys(text=SAMPLE) == [
        "stages",
        "variables",
        "job_one",
        "job_two",
    ]


@pytest.mark.infrastructure
def test_a_block_holds_the_lines_up_to_the_next_top_level_key(
    ci_reader: ModuleType,
) -> None:
    """Show that a block holds the lines up to the next top level key."""
    # Act
    lines = ci_reader.block(text=SAMPLE, key="job_two")

    # Assert
    assert [line.strip() for line in lines if line.strip()] == ["stage: publish"]
    assert ci_reader.block(text=SAMPLE, key="missing") == []
    assert "stage: lint" in ci_reader.block(text=SAMPLE, key="job_one")[0]


@pytest.mark.infrastructure
def test_a_scalar_is_found_with_or_without_quotes_or_a_dash(
    ci_reader: ModuleType,
) -> None:
    """Show that a scalar is found with or without quotes or a dash."""
    # Arrange
    job = ci_reader.block(text=SAMPLE, key="job_one")

    # Act / Assert
    assert ci_reader.scalar(lines=job, name="stage") == "lint"
    assert ci_reader.scalar(lines=job, name="when") == "manual"
    assert ci_reader.scalar(lines=job, name="if") == '$A == "b" && $C != "d"'
    assert ci_reader.scalar(lines=job, name="nothing") is None
    assert (
        ci_reader.scalar(
            lines=ci_reader.block(text=SAMPLE, key="variables"), name="KEY"
        )
        == "value"
    )


@pytest.mark.infrastructure
def test_lists_are_read_inline_or_as_dashed_lines(ci_reader: ModuleType) -> None:
    """Show that lists are read inline or as dashed lines."""
    # Arrange
    job = ci_reader.block(text=SAMPLE, key="job_one")

    # Act / Assert
    assert ci_reader.list_items(lines=job, name="needs") == ["lint", "test"]
    assert ci_reader.list_items(lines=job, name="script") == ["echo one", 'run "two"']
    assert ci_reader.list_items(lines=job, name="nothing") == []
    stages = ci_reader.block(text=SAMPLE, key="stages")
    assert [s.strip() for s in stages if s.strip()] == ["- lint", "- publish"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "line",
    [
        'UV_PUBLISH_PASSWORD="$CI_JOB_TOKEN" uv publish',
        "UV_PUBLISH_USERNAME=gitlab-ci-token uv publish",
        "  TOKEN_FOR_CHECK: $REGISTRY_CHECK_TOKEN",
    ],
)
def test_an_allowed_credential_reference_is_not_a_problem(
    ci_reader: ModuleType, line: str
) -> None:
    """Show that an allowed credential reference is not a problem."""
    # Act / Assert
    assert ci_reader.credential_problems(text=line + "\n") == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "line",
    [
        "  PASSWORD: hunter2",
        "UV_PUBLISH_PASSWORD=abc uv publish",
        '  api_token: "xyz"',
        "  user: someone",
    ],
)
def test_a_literal_credential_is_a_problem(ci_reader: ModuleType, line: str) -> None:
    """Show that a literal credential is a problem."""
    # Act / Assert
    assert len(ci_reader.credential_problems(text=line + "\n")) == 1


@pytest.mark.infrastructure
def test_comments_and_unrelated_assignments_are_ignored(ci_reader: ModuleType) -> None:
    """Show that comments and unrelated assignments are ignored."""
    # Arrange
    text = "# PASSWORD: x\ncache:\n  key: uv-$CI_COMMIT_REF_SLUG\nA: b\n"

    # Act / Assert
    assert ci_reader.credential_problems(text=text) == []


@pytest.mark.infrastructure
def test_a_matrix_is_read_as_one_map_per_entry(ci_reader: ModuleType) -> None:
    """Show that a matrix is read as one map per entry, with lists of values."""
    # Arrange
    lines = ci_reader.block(text=MATRIX_SAMPLE, key="job_three")

    # Act
    entries = ci_reader.matrix_entries(lines=lines)

    # Assert
    assert entries == [
        {"VERSION": ["1.0"], "FOLDER": ["one"]},
        {"VERSION": ["2.0", "2.1"], "FOLDER": ["two"]},
    ]


@pytest.mark.infrastructure
def test_a_block_without_a_matrix_has_no_entries(ci_reader: ModuleType) -> None:
    """Show that a block without a matrix gives no entries."""
    # Act / Assert
    assert (
        ci_reader.matrix_entries(lines=ci_reader.block(text=SAMPLE, key="job_one"))
        == []
    )
