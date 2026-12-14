"""Unit tests: the pure parts of ``tools/release_files.py`` (FR-022 to FR-024).

They parse made-up index pages, change logs, wheels and release answers; nothing is
downloaded and no command is run.
"""

# Standard libraries
import hashlib
import io
import zipfile
from collections.abc import Callable

# Third-party packages
import pytest

# Local application
from tools import release_files as rf

NAME = "advent-of-code-framework"
VERSION = "0.5.0"
SLUG = "someone/solver"
WHEEL = f"advent_of_code_framework-{VERSION}-py3-none-any.whl"
SDIST = f"advent_of_code_framework-{VERSION}.tar.gz"
CHANGELOG = f"""# Changelog

Intro text.

## [{VERSION}] - 2026-12-05

### Changed

- The project site moved.

## [0.4.0] - 2026-11-29

### Added

- Something older.
"""


def sha256(*, data: bytes) -> str:
    """Return the hexadecimal sha256 of ``data``."""
    return hashlib.sha256(data).hexdigest()


PAGE = "http://registry.example.test/simple/advent-of-code-framework/"


def anchor(*, name: str, digest: str = "ab" * 32, href: str | None = None) -> str:
    """Return one index link as a PEP 503 page writes it."""
    target = href if href is not None else f"../../files/{name}#sha256={digest}"
    return f'<a href="{target}">{name}</a><br/>'


def page(*links: str) -> str:
    """Return a made-up simple index page holding ``links``."""
    return "<html><body>" + "\n".join(links) + "</body></html>"


@pytest.mark.unit
def test_parse_index_resolves_links_and_reads_the_hash() -> None:
    """Show that parse index resolves links and reads the hash."""
    # Act
    links = rf.parse_index(html=page(anchor(name=WHEEL)), page_url=PAGE)

    # Assert
    assert links == [
        rf.Link(
            name=WHEEL,
            url=f"http://registry.example.test/files/{WHEEL}",
            sha256="ab" * 32,
        )
    ]


@pytest.mark.unit
def test_parse_index_keeps_a_link_without_a_hash_with_an_empty_hash() -> None:
    """Show that parse index keeps a link without a hash with an empty hash."""
    # Act
    links = rf.parse_index(
        html=page(anchor(name=SDIST, href=f"/files/{SDIST}")), page_url=PAGE
    )

    # Assert
    assert links[0].sha256 == ""


@pytest.mark.unit
def test_parse_index_ignores_anchors_without_an_address() -> None:
    """Show that parse index ignores anchors without an address."""
    # Act / Assert
    assert (
        rf.parse_index(html="<a>no address</a><a name='x'>y</a>", page_url=PAGE) == []
    )


@pytest.mark.unit
def test_select_files_picks_the_wheel_and_sdist_of_the_version() -> None:
    """Show that select files picks the wheel and sdist of the version."""
    # Arrange
    links = rf.parse_index(
        html=page(
            anchor(name=WHEEL),
            anchor(name=SDIST),
            anchor(name="advent_of_code_framework-0.4.0-py3-none-any.whl"),
            anchor(name="advent_of_code_framework-0.4.0.tar.gz"),
        ),
        page_url=PAGE,
    )

    # Act
    wheel, sdist = rf.select_files(links=links, name=NAME, version=VERSION)

    # Assert
    assert (wheel.name, sdist.name) == (WHEEL, SDIST)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("names", "message"),
    [
        ([SDIST], "found 0 wheels"),
        ([WHEEL], "found 0 source distributions"),
        ([WHEEL, WHEEL.replace("py3-none", "py2.py3-none"), SDIST], "found 2 wheels"),
    ],
)
def test_select_files_needs_exactly_one_of_each(names: list[str], message: str) -> None:
    """Show that select files needs exactly one of each."""
    # Arrange
    links = rf.parse_index(html=page(*(anchor(name=n) for n in names)), page_url=PAGE)

    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match=message):
        rf.select_files(links=links, name=NAME, version=VERSION)


@pytest.mark.unit
def test_select_files_needs_a_hash_on_each_link() -> None:
    """Show that select files needs a hash on each link."""
    # Arrange
    links = rf.parse_index(
        html=page(anchor(name=WHEEL), anchor(name=SDIST, href=f"/f/{SDIST}")),
        page_url=PAGE,
    )

    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match="no sha256"):
        rf.select_files(links=links, name=NAME, version=VERSION)


@pytest.mark.unit
def test_wheel_version_reads_the_metadata(
    make_wheel: Callable[..., bytes],
) -> None:
    """Show that wheel version reads the metadata."""
    # Act / Assert
    assert rf.wheel_version(data=make_wheel(version="1.2.3")) == "1.2.3"


EMPTY_ZIP = b"PK\x05\x06" + b"\0" * 18


@pytest.mark.unit
@pytest.mark.parametrize("data", [b"not a zip", EMPTY_ZIP])
def test_wheel_version_rejects_a_broken_wheel(data: bytes) -> None:
    """Show that wheel version rejects a broken wheel."""
    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match="wheel"):
        rf.wheel_version(data=data)


@pytest.mark.unit
def test_wheel_version_rejects_a_wheel_with_several_metadata_files() -> None:
    """Show that wheel version rejects a wheel with several metadata files."""
    # Arrange
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for folder in ("one-1.0.0.dist-info", "two-1.0.0.dist-info"):
            archive.writestr(f"{folder}/METADATA", "Version: 1.0.0\n")

    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match="no single METADATA"):
        rf.wheel_version(data=buffer.getvalue())


@pytest.mark.unit
def test_changelog_entry_returns_the_body_of_the_version() -> None:
    """Show that changelog entry returns the body of the version."""
    # Act
    entry = rf.changelog_entry(text=CHANGELOG, version=VERSION)

    # Assert
    assert entry == "### Changed\n\n- The project site moved.\n"


@pytest.mark.unit
def test_changelog_entry_of_the_last_version_runs_to_the_end() -> None:
    """Show that changelog entry of the last version runs to the end."""
    # Act
    entry = rf.changelog_entry(text=CHANGELOG, version="0.4.0")

    # Assert
    assert entry == "### Added\n\n- Something older.\n"


@pytest.mark.unit
def test_changelog_entry_of_an_unknown_version_is_refused() -> None:
    """Show that changelog entry of an unknown version is refused."""
    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match=r"no entry \[9\.9\.9\]"):
        rf.changelog_entry(text=CHANGELOG, version="9.9.9")


@pytest.mark.unit
@pytest.mark.parametrize(
    "url",
    [
        f"https://github.com/{SLUG}",
        f"https://github.com/{SLUG}/",
        f"https://github.com/{SLUG}.git",
    ],
)
def test_repository_slug_reads_owner_and_name(url: str) -> None:
    """Show that repository slug reads owner and name."""
    # Act / Assert
    assert rf.repository_slug(url=url) == SLUG


@pytest.mark.unit
@pytest.mark.parametrize(
    "url",
    ["http://git.example.test/group/name", "https://github.com/only-owner", ""],
)
def test_repository_slug_refuses_what_is_not_a_github_repository(url: str) -> None:
    """Show that repository slug refuses what is not a github repository."""
    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match="not a GitHub repository"):
        rf.repository_slug(url=url)


@pytest.mark.unit
def test_upload_command_verifies_the_tag_and_never_replaces() -> None:
    """Show that upload command verifies the tag and never replaces."""
    # Act
    command = rf.upload_command(
        version=VERSION,
        slug=SLUG,
        notes="out/notes.md",
        files=["out/a.whl", "out/b.tar.gz"],
    )

    # Assert
    assert command == [
        "gh",
        "release",
        "create",
        f"v{VERSION}",
        "--repo",
        SLUG,
        "--verify-tag",
        "--title",
        f"v{VERSION}",
        "--notes-file",
        "out/notes.md",
        "out/a.whl",
        "out/b.tar.gz",
    ]
    assert "--clobber" not in command


def release(*assets: tuple[str, str]) -> dict[str, object]:
    """Return a made-up GitHub release answer with ``(name, address)`` assets."""
    return {
        "tag_name": f"v{VERSION}",
        "assets": [{"name": n, "browser_download_url": u} for n, u in assets],
    }


@pytest.mark.unit
def test_release_problems_is_empty_when_names_and_hashes_match() -> None:
    """Show that release problems is empty when names and hashes match."""
    # Arrange
    blobs = {"u1": b"one", "u2": b"two"}
    local = {WHEEL: sha256(data=b"one"), SDIST: sha256(data=b"two")}

    # Act
    problems = rf.release_problems(
        release=release((WHEEL, "u1"), (SDIST, "u2")),
        local=local,
        fetch=blobs.__getitem__,
    )

    # Assert
    assert problems == []


@pytest.mark.unit
def test_release_problems_reports_a_changed_a_missing_and_an_extra_asset() -> None:
    """Show that release problems reports a changed a missing and an extra asset."""
    # Arrange
    blobs = {"u1": b"changed", "u3": b"extra"}
    local = {WHEEL: sha256(data=b"one"), SDIST: sha256(data=b"two")}

    # Act
    problems = rf.release_problems(
        release=release((WHEEL, "u1"), ("notes.txt", "u3")),
        local=local,
        fetch=blobs.__getitem__,
    )

    # Assert
    assert problems == [
        f"{WHEEL}: sha256 differs from the registry file",
        f"{SDIST}: missing on the release",
        "notes.txt: not a release file",
    ]


@pytest.mark.unit
def test_release_problems_reports_an_answer_without_assets() -> None:
    """Show that release problems reports an answer without assets."""
    # Act
    problems = rf.release_problems(
        release={"tag_name": "v0"}, local={WHEEL: "x"}, fetch=lambda _: b""
    )

    # Assert
    assert problems == [f"{WHEEL}: missing on the release"]


@pytest.mark.unit
def test_dist_names_follow_the_packaging_rules() -> None:
    """Show that dist names follow the packaging rules."""
    # Act / Assert
    assert rf.file_stem(name="Advent_of.Code-Framework") == "advent_of_code_framework"
    assert rf.page_name(name="Advent_of.Code-Framework") == "advent-of-code-framework"


@pytest.mark.unit
def test_fetch_refuses_an_address_that_is_not_http() -> None:
    """Show that fetch refuses an address that is not http."""
    # Act / Assert
    with pytest.raises(rf.ReleaseFilesError, match="not an http address"):
        rf.fetch("file:///etc/hostname")


@pytest.mark.unit
def test_the_module_can_run_as_a_script(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that the module can run as a script."""
    # Arrange
    import runpy  # noqa: PLC0415  # only this test needs it
    import sys  # noqa: PLC0415  # only this test needs it

    monkeypatch.setattr(sys, "argv", ["release_files", "--bad-option"])
    monkeypatch.delitem(sys.modules, "tools.release_files", raising=False)

    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("tools.release_files", run_name="__main__")

    assert caught.value.code == 2
    assert capsys.readouterr().out == ""
