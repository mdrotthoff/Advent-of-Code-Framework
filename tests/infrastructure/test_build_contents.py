"""Integration tests: what the built wheel and source distribution contain.

Both are built offline from the repository into a temporary folder (FR-009, FR-010,
FR-016, FR-025, SC-003). pytest-socket does not cover a child process, so the build is
told to stay offline (``--offline`` and ``UV_OFFLINE``); a build that needed the network
would fail here. Nothing is written to the repository's ``dist/``.

Decision (feature 007): the source distribution holds the README (the long description)
but not ``CHANGELOG.md``; the change log is linked by address from the project URLs.
"""

# Standard libraries
import email
import email.message
import tarfile
import tomllib
import zipfile
from pathlib import Path

# Third-party packages
import pytest
from packaging.requirements import Requirement

# Local application
from aoc_framework import _about
from tools import history_audit as audit
from tools import session_snapshot

EXPECTED_DEPENDENCIES = {
    "advent-of-code-data>=2.2.1,<3",
    "aocd-example-parser>=2026.12.12",
    "urllib3>=2",
}
SDIST_FILES = {
    "PKG-INFO",
    "pyproject.toml",
    "pyproject.toml.orig",
    "LICENSE",
    "README.md",
}
FORBIDDEN_IN_SDIST = (
    "src/aoc/",
    "src/utils/",
    "tests/",
    "specs/",
    "docs/",
    "coverage/",
    "local/",
    "aoc-data/",
    ".specify/",
    ".claude/",
    "uv.lock",
    "CHANGELOG.md",
    "PYTEST.md",
    "PYTHON.md",
    "LOGGING.md",
    "behavior/",
)


def wheel_files(*, wheel: Path) -> list[str]:
    """Return the file entries (not directory entries) of the wheel."""
    with zipfile.ZipFile(wheel) as archive:
        return [name for name in archive.namelist() if not name.endswith("/")]


@pytest.mark.infrastructure
def test_the_wheel_holds_only_the_framework_and_its_metadata(
    built: dict[str, Path],
) -> None:
    """Show that the wheel holds only the framework and its metadata."""
    # Arrange
    files = wheel_files(wheel=built["wheel"])
    dist_info = f"advent_of_code_framework-{_about.VERSION}.dist-info"

    # Act / Assert
    assert {name.split("/")[0] for name in files} == {"aoc_framework", dist_info}
    assert "aoc_framework/py.typed" in files
    assert f"{dist_info}/licenses/LICENSE" in files
    assert not [
        name for name in files if "__pycache__" in name or name.endswith(".pyc")
    ]
    assert "aoc_framework/_about.py" in files


@pytest.mark.infrastructure
def test_neither_archive_holds_the_repository_tools(built: dict[str, Path]) -> None:
    """Show that neither archive holds the repository tools."""
    # Arrange
    with tarfile.open(built["sdist"]) as archive:
        sdist_names = archive.getnames()

    # Act
    wheel_names = wheel_files(wheel=built["wheel"])

    # Assert
    assert not [name for name in wheel_names if "tools" in name.split("/")]
    assert not [
        name for name in sdist_names if "/tools/" in name or "session_snapshot" in name
    ]


@pytest.mark.infrastructure
def test_the_wheel_metadata_names_the_package_licence_and_dependencies(
    built: dict[str, Path],
) -> None:
    """Show that the wheel metadata names the package licence and dependencies."""
    # Act
    with zipfile.ZipFile(built["wheel"]) as archive:
        name = next(n for n in archive.namelist() if n.endswith("/METADATA"))
        metadata = email.message_from_bytes(archive.read(name))

    # Assert
    assert metadata["Name"] == "advent-of-code-framework"
    assert metadata["Version"] == _about.VERSION
    assert metadata["License-Expression"] == "MIT"
    assert "LICENSE" in (metadata.get_all("License-File") or [])
    assert metadata["Requires-Python"] == ">=3.13"
    required = {Requirement(text) for text in metadata.get_all("Requires-Dist") or []}
    assert required == {Requirement(text) for text in EXPECTED_DEPENDENCIES}


@pytest.mark.infrastructure
def test_the_source_distribution_holds_only_the_framework_and_its_project_files(
    built: dict[str, Path],
) -> None:
    """Show that the sdist holds only the framework and its project files."""
    # Arrange
    with tarfile.open(built["sdist"]) as archive:
        members = [member.name for member in archive.getmembers() if member.isfile()]
    top = {name.split("/")[0] for name in members}
    relative = [name.split("/", 1)[1] for name in members]

    # Act / Assert
    assert top == {f"advent_of_code_framework-{_about.VERSION}"}
    assert {name for name in relative if "/" not in name} == SDIST_FILES
    assert all(
        name in SDIST_FILES or name.startswith("src/aoc_framework/")
        for name in relative
    )
    assert "src/aoc_framework/py.typed" in relative
    assert not [name for name in relative if name.startswith(FORBIDDEN_IN_SDIST)]
    assert not [name for name in relative if "__pycache__" in name]


PRIVATE_HEADERS = {"Author", "Author-email", "Project-URL"}


def wheel_metadata(*, wheel: Path) -> email.message.Message:
    """Return the parsed ``METADATA`` of the wheel."""
    with zipfile.ZipFile(wheel) as archive:
        name = next(n for n in archive.namelist() if n.endswith("/METADATA"))
        return email.message_from_bytes(archive.read(name))


def sdist_metadata(*, sdist: Path) -> email.message.Message:
    """Return the parsed ``PKG-INFO`` of the source distribution."""
    with tarfile.open(sdist) as archive:
        member = next(m for m in archive.getmembers() if m.name.endswith("/PKG-INFO"))
        extracted = archive.extractfile(member)
        assert extracted is not None
        return email.message_from_bytes(extracted.read())


def body_of(*, metadata: email.message.Message) -> str:
    """Return the long description (the message body) as text."""
    payload = metadata.get_payload(decode=True)
    assert isinstance(payload, bytes)
    return payload.decode("utf-8")


def both_metadata(*, built: dict[str, Path]) -> list[email.message.Message]:
    """Return the metadata of the wheel and of the source distribution."""
    return [
        wheel_metadata(wheel=built["wheel"]),
        sdist_metadata(sdist=built["sdist"]),
    ]


@pytest.mark.infrastructure
def test_both_archives_carry_the_registry_page_metadata(
    built: dict[str, Path], repository_root: Path
) -> None:
    """Show that both archives carry the registry page metadata."""
    # Arrange
    project = tomllib.loads(
        (repository_root / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    [author] = project["authors"]

    # Act / Assert
    for metadata in both_metadata(built=built):
        assert metadata["Author"] == author["name"]
        assert metadata["Author-email"] == f"{author['name']} <{author['email']}>"
        assert metadata["Keywords"] == ",".join(project["keywords"])
        assert set(project["classifiers"]) <= set(metadata.get_all("Classifier") or [])
        assert metadata["License-Expression"] == "MIT"
        assert metadata["Description-Content-Type"] == "text/markdown"
        assert sorted(metadata.get_all("Project-URL") or []) == sorted(
            f"{name}, {url}" for name, url in project["urls"].items()
        )
        assert f"Repository, {project['urls']['Repository']}" in (
            metadata.get_all("Project-URL") or []
        )
        assert project["urls"]["Repository"].startswith("https://github.com/")
        readme = (repository_root / "README.md").read_text(encoding="utf-8")
        body = body_of(metadata=metadata)
        assert body.strip() == readme.strip()


@pytest.mark.infrastructure
def test_the_metadata_holds_private_terms_only_in_the_allowed_fields(
    built: dict[str, Path], repository_root: Path
) -> None:
    """Show that the metadata holds private terms only in the allowed fields."""
    # Arrange
    terms = audit.load_data_file(
        path=repository_root / "tools" / "history_audit.toml"
    ).terms

    # Act / Assert
    for metadata in both_metadata(built=built):
        for name, value in metadata.items():
            if name not in PRIVATE_HEADERS:
                assert not audit.has_private_term(text=value, terms=terms), name
            assert session_snapshot.scan_text(value) == [], name
        assert session_snapshot.scan_text(body_of(metadata=metadata)) == []


@pytest.mark.infrastructure
def test_no_package_file_holds_a_token_or_a_private_term(
    built: dict[str, Path], repository_root: Path
) -> None:
    """Show that no package file holds a token or a private term."""
    # Arrange
    terms = audit.load_data_file(
        path=repository_root / "tools" / "history_audit.toml"
    ).terms
    texts: dict[str, str] = {}
    with zipfile.ZipFile(built["wheel"]) as archive:
        for name in archive.namelist():
            if name.startswith("aoc_framework/") and name.endswith(".py"):
                texts[f"wheel:{name}"] = archive.read(name).decode("utf-8")

    # Act
    with tarfile.open(built["sdist"]) as archive:
        for member in archive.getmembers():
            if "/src/aoc_framework/" in member.name and member.name.endswith(".py"):
                extracted = archive.extractfile(member)
                assert extracted is not None
                texts[f"sdist:{member.name}"] = extracted.read().decode("utf-8")

    # Assert
    assert len(texts) >= 40
    assert [n for n, t in texts.items() if session_snapshot.scan_text(t)] == []
    assert [
        n for n, t in texts.items() if audit.has_private_term(text=t, terms=terms)
    ] == []
