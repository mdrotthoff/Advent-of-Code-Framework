"""Unit tests: the decisions of the registry check, without a server.

The name and version come from a made-up project file. The fake ``git`` is a script on a
patched ``PATH``. Tokens and URLs are made up or built at run time.
"""

# Standard libraries
import os
import stat
import sys
import time
from collections.abc import Callable
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import registry_check as check

NAME = "advent-of-code-framework"
URL_WITH_SECRET = "https://gitlab-ci-token:" + "s3cr" + "et@gitlab.example/p.git"


def entry(name: str = NAME, version: str = "0.3.0", **extra: object) -> dict:
    """Return one listed package entry."""
    return {"name": name, "version": version, **extra}


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Advent_of.Code-Framework", NAME),
        ("advent--of__code", "advent-of-code"),
        ("Plain", "plain"),
    ],
)
def test_names_are_normalised_as_in_pep_503(raw: str, expected: str) -> None:
    """Show that names are normalised as in pep 503."""
    # Act / Assert
    assert check.normalise(name=raw) == expected


@pytest.mark.unit
def test_the_package_is_read_from_the_project_file(pyproject: Path) -> None:
    """Show that the package is read from the project file."""
    # Act / Assert
    assert check.read_package(pyproject=pyproject) == (
        "Advent_of.Code-Framework",
        "0.3.0",
    )


@pytest.mark.unit
def test_an_unreadable_project_file_cannot_be_checked(tmp_path: Path) -> None:
    """Show that an unreadable project file cannot be checked."""
    # Act / Assert
    with pytest.raises(check.CheckError, match="project file"):
        check.read_package(pyproject=tmp_path / "missing.toml")


@pytest.mark.unit
def test_a_project_file_without_name_or_version_cannot_be_checked(
    tmp_path: Path,
) -> None:
    """Show that a project file without name or version cannot be checked."""
    # Arrange
    path = tmp_path / "p.toml"
    path.write_text("[project]\nname = 'x'\n", encoding="utf-8")

    # Act / Assert
    with pytest.raises(check.CheckError, match="project file"):
        check.read_package(pyproject=path)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("entries", "expected"),
    [
        ([], False),
        ([entry()], True),
        ([entry(name="Advent_Of.Code_Framework")], True),
        ([entry(version="0.3.1")], False),
        ([entry(version="0.3")], False),
        ([entry(version="0.3.0.post1")], False),
        ([entry(name=NAME + "-extra")], False),
        ([entry(name="other"), entry(), entry(version="9")], True),
        ([entry(status="pending_destruction")], True),
    ],
)
def test_a_package_is_listed_only_for_the_same_name_and_exact_version(
    entries: list[dict], expected: bool
) -> None:
    """Show that a package is listed only for the same name and exact version."""
    # Act / Assert
    assert check.is_listed(entries=entries, name=NAME, version="0.3.0") is expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "entries",
    [
        [{"version": "1"}],
        [{"name": NAME}],
        [{"name": 1, "version": "1"}],
        [{"name": NAME, "version": None}],
        ["text"],
    ],
)
def test_an_entry_without_a_name_or_version_cannot_be_checked(
    entries: list[object],
) -> None:
    """Show that an entry without a name or version cannot be checked."""
    # Act / Assert
    with pytest.raises(check.CheckError, match="entry"):
        check.is_listed(entries=entries, name=NAME, version="0.3.0")


@pytest.mark.unit
def test_the_job_token_is_sent_as_job_token_by_default(token: str) -> None:
    """Show that the job token is sent as job token by default."""
    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=[]),
        environment={"CI_API_V4_URL": "u", "CI_PROJECT_ID": "7", "CI_JOB_TOKEN": token},
    )

    # Assert
    assert (settings.header, settings.token) == ("JOB-TOKEN", token)


@pytest.mark.unit
def test_the_alternative_token_wins_and_is_sent_as_private_token(token: str) -> None:
    """Show that the alternative token wins and is sent as private token."""
    # Arrange
    other = token + "-alt"

    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=[]),
        environment={
            "CI_API_V4_URL": "u",
            "CI_PROJECT_ID": "7",
            "CI_JOB_TOKEN": token,
            "REGISTRY_CHECK_TOKEN": other,
        },
    )

    # Assert
    assert (settings.header, settings.token) == ("PRIVATE-TOKEN", other)


@pytest.mark.unit
def test_the_options_override_the_environment_and_name_the_token_variable() -> None:
    """Show that the options override the environment and name the token variable."""
    # Arrange
    arguments = check.parse_arguments(
        argv=[
            "--api-url", "http://x/api",
            "--project-id", "9",
            "--token-env", "MY_TOKEN",
        ]
    )  # fmt: skip

    # Act
    settings = check.build_settings(
        arguments=arguments,
        environment={"CI_API_V4_URL": "u", "CI_PROJECT_ID": "7", "MY_TOKEN": "t"},
    )

    # Assert
    assert (settings.api_url, settings.project_id, settings.token) == (
        "http://x/api",
        "9",
        "t",
    )


@pytest.mark.unit
@pytest.mark.parametrize("missing", ["CI_API_V4_URL", "CI_PROJECT_ID", "CI_JOB_TOKEN"])
def test_a_missing_setting_cannot_be_checked_and_names_the_variable(
    missing: str, token: str
) -> None:
    """Show that a missing setting cannot be checked and names the variable."""
    # Arrange
    environment = {
        "CI_API_V4_URL": "u",
        "CI_PROJECT_ID": "7",
        "CI_JOB_TOKEN": token,
    }
    del environment[missing]

    # Act / Assert
    with pytest.raises(check.CheckError, match=missing) as caught:
        check.build_settings(
            arguments=check.parse_arguments(argv=[]), environment=environment
        )

    assert token not in str(caught.value)


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv", [["--nonsense"], ["--api-url"], ["extra"], ["--probe", "--probe", "x"]]
)
def test_a_bad_argument_gives_exit_status_two(argv: list[str]) -> None:
    """Show that a bad argument gives exit status two."""
    # Act / Assert
    assert check.main(argv=argv, environment={}) == 2


def install_fake_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str
) -> None:
    """Put a ``git`` shell script first on ``PATH``."""
    folder = tmp_path / "bin"
    folder.mkdir()
    program = folder / "git"
    program.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


@pytest.fixture
def tip_environment(token: str) -> Callable[..., dict[str, str]]:
    """Return a builder of the environment for ``--require-tip``."""

    def build(url: str, commit: str, branch: str = "main") -> dict[str, str]:
        return {
            "CI_API_V4_URL": "http://127.0.0.1:9/api/v4",
            "CI_PROJECT_ID": "7",
            "CI_JOB_TOKEN": token,
            "CI_REPOSITORY_URL": url,
            "CI_COMMIT_SHA": commit,
            "CI_DEFAULT_BRANCH": branch,
        }

    return build


@pytest.mark.unit
def test_the_tip_of_a_local_remote_is_read_and_compared(
    remote_repo: tuple[Path, str], tip_environment: Callable[..., dict[str, str]]
) -> None:
    """Show that the tip of a local remote is read and compared."""
    # Arrange
    path, tip = remote_repo

    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment(str(path), tip),
    )

    # Assert
    assert check.is_tip(settings=settings) is True
    other = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment(str(path), "b" * 40),
    )
    assert check.is_tip(settings=other) is False
    missing_branch = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment(str(path), tip, branch="nope"),
    )
    assert check.is_tip(settings=missing_branch) is False


@pytest.mark.unit
def test_an_unreadable_remote_is_not_the_tip(
    tmp_path: Path, tip_environment: Callable[..., dict[str, str]]
) -> None:
    """Show that an unreadable remote is not the tip."""
    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment(str(tmp_path / "nothing"), "a" * 40),
    )

    # Assert
    assert check.is_tip(settings=settings) is False


@pytest.mark.unit
def test_empty_output_from_git_is_not_the_tip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tip_environment: Callable[..., dict[str, str]],
) -> None:
    """Show that empty output from git is not the tip."""
    # Arrange
    install_fake_git(tmp_path, monkeypatch, "exit 0\n")

    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment("anything", "a" * 40),
    )

    # Assert
    assert check.is_tip(settings=settings) is False


@pytest.mark.unit
def test_a_commit_that_only_starts_like_the_tip_is_not_the_tip(
    remote_repo: tuple[Path, str], tip_environment: Callable[..., dict[str, str]]
) -> None:
    """Show that a commit that only starts like the tip is not the tip."""
    # Arrange
    path, tip = remote_repo
    near = tip[:-1] + ("0" if tip[-1] != "0" else "1")

    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment(str(path), near),
    )

    # Assert
    assert check.is_tip(settings=settings) is False


@pytest.mark.unit
def test_a_failing_git_is_not_the_tip_even_if_it_printed_the_commit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tip_environment: Callable[..., dict[str, str]],
) -> None:
    """Show that a failing git is not the tip even if it printed the commit."""
    # Arrange
    commit = "a" * 40
    install_fake_git(
        tmp_path, monkeypatch, f"printf '{commit}\\trefs/heads/main\\n'\nexit 3\n"
    )

    # Act
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment("anything", commit),
    )

    # Assert
    assert check.is_tip(settings=settings) is False


@pytest.mark.unit
def test_a_hung_git_is_stopped_by_the_timeout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tip_environment: Callable[..., dict[str, str]],
) -> None:
    """Show that a hung git is stopped by the timeout."""
    # Arrange
    install_fake_git(tmp_path, monkeypatch, "sleep 30\n")
    monkeypatch.setattr(check, "TIMEOUT", 0.5)
    settings = check.build_settings(
        arguments=check.parse_arguments(argv=["--require-tip"]),
        environment=tip_environment("anything", "a" * 40),
    )

    # Act
    started = time.monotonic()

    # Assert
    assert check.is_tip(settings=settings) is False
    assert time.monotonic() - started < 10


@pytest.mark.unit
def test_a_missing_tip_setting_cannot_be_checked(token: str) -> None:
    """Show that a missing tip setting cannot be checked."""
    # Act / Assert
    with pytest.raises(check.CheckError, match="CI_COMMIT_SHA"):
        check.build_settings(
            arguments=check.parse_arguments(argv=["--require-tip"]),
            environment={
                "CI_API_V4_URL": "u",
                "CI_PROJECT_ID": "7",
                "CI_JOB_TOKEN": token,
                "CI_REPOSITORY_URL": "x",
                "CI_DEFAULT_BRANCH": "main",
            },
        )


@pytest.mark.unit
def test_the_repository_url_is_never_printed_even_if_git_prints_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    tip_environment: Callable[..., dict[str, str]],
    pyproject: Path,
) -> None:
    """Show that the repository url is never printed even if git prints it."""
    # Arrange
    install_fake_git(tmp_path, monkeypatch, 'echo "fatal: $2" >&2\nexit 128\n')
    environment = tip_environment(URL_WITH_SECRET, "a" * 40)

    # Act
    status = check.main(
        argv=["--require-tip", "--pyproject", str(pyproject)], environment=environment
    )

    # Assert
    captured = capfd.readouterr()
    assert status == 1
    assert "this commit is not the tip of main" in captured.err
    assert "s3cr" + "et" not in captured.out + captured.err
    assert "gitlab.example" not in captured.out + captured.err


@pytest.mark.unit
def test_the_module_can_run_as_a_script(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that the module can run as a script."""
    # Arrange
    import runpy  # noqa: PLC0415  # only this test needs it

    monkeypatch.setattr(sys, "argv", ["registry_check", "--bad-option"])
    monkeypatch.delitem(sys.modules, "tools.registry_check")

    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("tools.registry_check", run_name="__main__")

    assert caught.value.code == 2
    assert capsys.readouterr().out == ""


@pytest.mark.unit
def test_a_name_or_version_that_is_not_text_cannot_be_checked(tmp_path: Path) -> None:
    """Show that a name or version that is not text cannot be checked."""
    # Arrange
    path = tmp_path / "p.toml"
    path.write_text("[project]\nname = 'x'\nversion = 3\n", encoding="utf-8")

    # Act / Assert
    with pytest.raises(check.CheckError, match="project file"):
        check.read_package(pyproject=path)
