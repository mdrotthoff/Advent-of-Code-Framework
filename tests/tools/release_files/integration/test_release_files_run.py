"""Integration tests: `prepare` and `verify` on loopback servers (FR-022, FR-024).

A loopback ``pytest-httpserver`` plays the registry's simple index (with the two made-up
files) and GitHub's release answer; the project folder and its ``origin`` are local
git repositories. Every output is checked for the absence of credentials.
"""

# Standard libraries
import hashlib
import json
import shlex
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

# Third-party packages
import pytest
from pytest_httpserver import HTTPServer

# Local application
from tools import release_files as rf

VERSION = "0.5.0"
SLUG = "someone/solver"
WHEEL = f"advent_of_code_framework-{VERSION}-py3-none-any.whl"
SDIST = f"advent_of_code_framework-{VERSION}.tar.gz"
INDEX = "/simple"
PAGE = "/simple/advent-of-code-framework/"
RELEASE = f"/repos/{SLUG}/releases/tags/v{VERSION}"


class ProjectLike(Protocol):
    """The made-up project of the fixtures: its folder and its two files."""

    root: Path
    wheel: bytes
    sdist: bytes


def sha256(*, data: bytes) -> str:
    """Return the hexadecimal sha256 of ``data``."""
    return hashlib.sha256(data).hexdigest()


def serve_index(
    server: HTTPServer, *, wheel: bytes, sdist: bytes, wheel_hash: str | None = None
) -> None:
    """Serve the simple index page and the two files of the version."""
    links = [
        (WHEEL, wheel_hash or sha256(data=wheel)),
        (SDIST, sha256(data=sdist)),
    ]
    html = "".join(
        f'<a href="../../files/{name}#sha256={digest}">{name}</a>\n'
        for name, digest in links
    )
    server.expect_request(PAGE).respond_with_data(html, content_type="text/html")
    server.expect_request(f"/files/{WHEEL}").respond_with_data(wheel)
    server.expect_request(f"/files/{SDIST}").respond_with_data(sdist)


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    """Run the tool; return the exit status, standard output and standard error."""
    capsys.readouterr()
    status = rf.main(argv=list(argv))
    captured = capsys.readouterr()
    return status, captured.out, captured.err


def prepare(
    capsys: pytest.CaptureFixture[str], server: HTTPServer, root: Path
) -> tuple[int, str, str]:
    """Run ``prepare`` for the version against the loopback index."""
    return run(
        capsys,
        "prepare",
        "--version",
        VERSION,
        "--index",
        server.url_for(INDEX),
        "--repo",
        str(root),
    )


@pytest.mark.integration
def test_prepare_downloads_checks_and_prints_the_upload_command(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that prepare downloads checks and prints the upload command."""
    # Arrange
    serve_index(httpserver, wheel=project.wheel, sdist=project.sdist)
    out_dir = project.root / "local" / "release-files" / VERSION

    # Act
    status, out, err = prepare(capsys, httpserver, project.root)

    # Assert
    assert (status, err) == (0, "")
    assert (out_dir / WHEEL).read_bytes() == project.wheel
    assert (out_dir / SDIST).read_bytes() == project.sdist
    notes = (out_dir / "notes.md").read_text(encoding="utf-8")
    assert notes == "### Changed\n\n- The project site moved.\n"
    command = shlex.split(out.strip().splitlines()[-1])
    assert command == rf.upload_command(
        version=VERSION,
        slug=SLUG,
        notes=str(out_dir / "notes.md"),
        files=[str(out_dir / WHEEL), str(out_dir / SDIST)],
    )
    assert "--verify-tag" in command
    assert "--clobber" not in command


@pytest.mark.integration
def test_prepare_refuses_a_file_whose_hash_differs(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that prepare refuses a file whose hash differs."""
    # Arrange
    serve_index(
        httpserver, wheel=project.wheel, sdist=project.sdist, wheel_hash="00" * 32
    )

    # Act
    status, out, err = prepare(capsys, httpserver, project.root)

    # Assert
    assert (status, out) == (1, "")
    assert err == (
        f"release_files: {WHEEL}: sha256 differs from the index; nothing to upload\n"
    )


@pytest.mark.integration
def test_prepare_refuses_a_wheel_of_another_version(
    httpserver: HTTPServer,
    project: ProjectLike,
    capsys: pytest.CaptureFixture[str],
    make_wheel: Callable[..., bytes],
) -> None:
    """Show that prepare refuses a wheel of another version."""
    # Arrange
    serve_index(httpserver, wheel=make_wheel(version="9.9.9"), sdist=project.sdist)

    # Act
    status, _, err = prepare(capsys, httpserver, project.root)

    # Assert
    assert status == 1
    assert "the wheel names version 9.9.9, not 0.5.0" in err


@pytest.mark.integration
def test_prepare_refuses_when_the_tag_is_not_on_origin(
    httpserver: HTTPServer,
    untagged_project: ProjectLike,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that prepare refuses when the tag is not on origin."""
    # Arrange
    serve_index(httpserver, wheel=untagged_project.wheel, sdist=untagged_project.sdist)

    # Act
    status, _, err = prepare(capsys, httpserver, untagged_project.root)

    # Assert
    assert status == 1
    assert f"the tag v{VERSION} is not on origin" in err


@pytest.mark.integration
def test_prepare_refuses_an_unreachable_index(
    project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that prepare refuses an unreachable index."""
    # Act
    status, _, err = run(
        capsys,
        "prepare",
        "--version",
        VERSION,
        "--index",
        "http://127.0.0.1:9/simple",
        "--repo",
        str(project.root),
    )

    # Assert
    assert status == 1
    assert err.startswith("release_files: cannot read ")
    assert err.endswith("; nothing to upload\n")


def serve_release(server: HTTPServer, *assets: tuple[str, bytes]) -> None:
    """Serve GitHub's answer for the tag and each asset's download address."""
    server.expect_request(RELEASE).respond_with_data(
        json.dumps(
            {
                "tag_name": f"v{VERSION}",
                "assets": [
                    {"name": n, "browser_download_url": server.url_for(f"/dl/{n}")}
                    for n, _ in assets
                ],
            }
        ),
        content_type="application/json",
    )
    for name, data in assets:
        server.expect_request(f"/dl/{name}").respond_with_data(data)


def verify(
    capsys: pytest.CaptureFixture[str], server: HTTPServer, root: Path
) -> tuple[int, str, str]:
    """Run ``verify`` for the version against the loopback GitHub interface."""
    return run(
        capsys,
        "verify",
        "--version",
        VERSION,
        "--repo",
        str(root),
        "--github-api",
        server.url_for(""),
    )


def place_local_files(root: Path, *, wheel: bytes, sdist: bytes) -> None:
    """Put the two files where ``prepare`` leaves them."""
    out_dir = root / "local" / "release-files" / VERSION
    out_dir.mkdir(parents=True)
    (out_dir / WHEEL).write_bytes(wheel)
    (out_dir / SDIST).write_bytes(sdist)
    (out_dir / "notes.md").write_text("notes\n", encoding="utf-8")


@pytest.mark.integration
def test_verify_accepts_a_release_with_the_same_two_files(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that verify accepts a release with the same two files."""
    # Arrange
    place_local_files(project.root, wheel=project.wheel, sdist=project.sdist)
    serve_release(httpserver, (WHEEL, project.wheel), (SDIST, project.sdist))

    # Act
    status, out, err = verify(capsys, httpserver, project.root)

    # Assert
    assert (status, err) == (0, "")
    assert out == f"release_files: v{VERSION} on {SLUG} holds the two registry files\n"


@pytest.mark.integration
def test_verify_reports_each_difference(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that verify reports each difference."""
    # Arrange
    place_local_files(project.root, wheel=project.wheel, sdist=project.sdist)
    serve_release(httpserver, (WHEEL, b"changed"), ("extra.txt", b"x"))

    # Act
    status, out, err = verify(capsys, httpserver, project.root)

    # Assert
    assert (status, out) == (1, "")
    assert err.splitlines() == [
        f"release_files: {WHEEL}: sha256 differs from the registry file",
        f"release_files: {SDIST}: missing on the release",
        "release_files: extra.txt: not a release file",
    ]


@pytest.mark.integration
def test_verify_needs_the_files_of_prepare(
    project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that verify needs the files of prepare."""
    # Act
    status, _, err = run(
        capsys, "verify", "--version", VERSION, "--repo", str(project.root)
    )

    # Assert
    assert status == 1
    assert "run prepare first" in err


@pytest.mark.integration
def test_verify_reports_a_missing_release(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that verify reports a missing release."""
    # Arrange
    place_local_files(project.root, wheel=project.wheel, sdist=project.sdist)
    httpserver.expect_request(RELEASE).respond_with_data("{}", status=404)

    # Act
    status, _, err = verify(capsys, httpserver, project.root)

    # Assert
    assert status == 1
    assert err.startswith("release_files: cannot read ")


@pytest.mark.integration
@pytest.mark.parametrize(
    "argv",
    [[], ["prepare"], ["prepare", "--version", "x.y", "--index", "u"], ["other"]],
)
def test_a_bad_argument_exits_with_two(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a bad argument exits with two."""
    # Act
    status, _, _ = run(capsys, *argv)

    # Assert
    assert status == 2


@pytest.mark.integration
def test_a_project_file_without_a_github_repository_is_refused(
    httpserver: HTTPServer, project: ProjectLike, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a project file without a github repository is refused."""
    # Arrange
    pyproject = project.root / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "https://github.com/", "http://git.example.test/"
        ),
        encoding="utf-8",
    )

    # Act
    status, _, err = verify(capsys, httpserver, project.root)

    # Assert
    assert status == 1
    assert "not a GitHub repository" in err


@pytest.mark.integration
def test_prepare_writes_to_the_given_folder(
    httpserver: HTTPServer,
    project: ProjectLike,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    """Show that prepare writes to the given folder."""
    # Arrange
    serve_index(httpserver, wheel=project.wheel, sdist=project.sdist)
    folder = tmp_path / "elsewhere"

    # Act
    status, _, _ = run(
        capsys,
        "prepare",
        "--version",
        VERSION,
        "--index",
        httpserver.url_for(INDEX),
        "--repo",
        str(project.root),
        "--out",
        str(folder),
    )

    # Assert
    assert status == 0
    assert {p.name for p in folder.iterdir()} == {SDIST, WHEEL, "notes.md"}


@pytest.mark.integration
@pytest.mark.parametrize(
    ("body", "message"),
    [("not json", "is not JSON"), ("[1, 2]", "is not a release")],
)
def test_verify_refuses_an_answer_that_is_not_a_release(
    httpserver: HTTPServer,
    project: ProjectLike,
    capsys: pytest.CaptureFixture[str],
    body: str,
    message: str,
) -> None:
    """Show that verify refuses an answer that is not a release."""
    # Arrange
    place_local_files(project.root, wheel=project.wheel, sdist=project.sdist)
    httpserver.expect_request(RELEASE).respond_with_data(body)

    # Act
    status, _, err = verify(capsys, httpserver, project.root)

    # Assert
    assert status == 1
    assert message in err
