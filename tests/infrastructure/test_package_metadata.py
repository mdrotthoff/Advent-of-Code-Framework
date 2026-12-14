"""Unit tests: the project file carries the metadata of a registry page (FR-009).

The fields are read from ``pyproject.toml``. The private terms come from the audit data
file, never from a literal here, so this file holds none of them.
"""

# Standard libraries
import re
import tomllib
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit
from tools import session_snapshot

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
KEYWORDS = ["advent-of-code", "aocd", "aoc", "puzzle", "cache", "multi-user"]
CLASSIFIERS = [
    "Operating System :: POSIX",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
    "Programming Language :: Python :: 3.15",
]
URL_NAMES = {"Homepage", "Repository", "Changelog", "Issues"}
PRIVATE_FIELDS = {"authors", "urls"}
# The project site is the public GitHub repository (feature 012); owner and name are
# read from the project file, never written here.
GITHUB_REPOSITORY = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+")


def read_project(*, root: Path) -> dict:
    """Return the ``[project]`` table of the project file under ``root``."""
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)["project"]


def read_terms(*, root: Path) -> tuple[str, ...]:
    """Return the private terms of the audit data file under ``root``."""
    return audit.load_data_file(path=root / "tools" / "history_audit.toml").terms


@pytest.mark.infrastructure
def test_the_readme_is_the_long_description(repository_root: Path) -> None:
    """Show that the readme is the long description."""
    # Act / Assert
    assert read_project(root=repository_root)["readme"] == "README.md"


@pytest.mark.infrastructure
def test_there_is_one_author_with_a_name_and_an_email_address(
    repository_root: Path,
) -> None:
    """Show that there is one author with a name and an email address."""
    # Arrange
    project = read_project(root=repository_root)
    [author] = project["authors"]

    # Act / Assert
    assert author["name"] in read_terms(root=repository_root)
    assert EMAIL.fullmatch(author["email"])


@pytest.mark.infrastructure
def test_the_keywords_and_classifiers_are_the_fixed_lists(
    repository_root: Path,
) -> None:
    """Show that the keywords and classifiers are the fixed lists."""
    # Act
    project = read_project(root=repository_root)

    # Assert
    assert project["keywords"] == KEYWORDS
    assert project["classifiers"] == CLASSIFIERS
    assert not [c for c in project["classifiers"] if c.startswith("License ::")]


@pytest.mark.infrastructure
def test_the_licence_is_an_expression_and_a_file(repository_root: Path) -> None:
    """Show that the licence is an expression and a file."""
    # Act
    project = read_project(root=repository_root)

    # Assert
    assert project["license"] == "MIT"
    assert project["license-files"] == ["LICENSE"]


@pytest.mark.infrastructure
def test_the_four_urls_name_the_public_github_repository(
    repository_root: Path,
) -> None:
    """Show that the four urls name the public github repository."""
    # Arrange
    urls = read_project(root=repository_root)["urls"]
    repository = urls["Repository"]

    # Act / Assert
    assert set(urls) == URL_NAMES
    assert GITHUB_REPOSITORY.fullmatch(repository), repository
    assert urls["Homepage"] == repository
    assert urls["Changelog"] == f"{repository}/blob/main/CHANGELOG.md"
    assert urls["Issues"] == f"{repository}/issues"


@pytest.mark.infrastructure
def test_no_field_holds_token_like_text(repository_root: Path) -> None:
    """Show that no field holds token like text."""
    # Arrange
    project = read_project(root=repository_root)

    # Act / Assert
    assert session_snapshot.scan_text(repr(project)) == []


@pytest.mark.infrastructure
def test_private_terms_appear_only_in_the_author_and_url_fields(
    repository_root: Path,
) -> None:
    """Show that private terms appear only in the author and url fields."""
    # Arrange
    project = read_project(root=repository_root)
    terms = read_terms(root=repository_root)
    elsewhere = {k: v for k, v in project.items() if k not in PRIVATE_FIELDS}

    # Act / Assert
    assert not audit.has_private_term(text=repr(elsewhere), terms=terms)
    assert audit.has_private_term(text=repr(project["urls"]), terms=terms)
