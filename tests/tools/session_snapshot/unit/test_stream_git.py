"""Unit tests: the streaming git helper and the shared environment helpers.

A fake ``git`` script on a patched ``PATH`` stands in for git, so the output is
deterministic and no real repository is needed. The only waits are bounded loops.
"""

# Standard libraries
import os
import stat
import time
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import session_snapshot as snap

BOUND = 10.0  # seconds: a hard upper limit for every wait in this file


def fake_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    """Install a ``git`` shell script that runs ``script`` and put it first on PATH."""
    folder = tmp_path / "bin"
    folder.mkdir()
    program = folder / "git"
    program.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.unit
def test_the_environment_drops_every_git_variable_and_keeps_the_rest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the environment drops every git variable and keeps the rest."""
    # Arrange
    monkeypatch.setenv("GIT_DIR", "/decoy")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/decoy")
    monkeypatch.setenv("KEEP_ME", "yes")

    # Act
    environment = snap.git_environment()

    # Assert
    assert not [name for name in environment if name.startswith("GIT_")]
    assert environment["KEEP_ME"] == "yes"


@pytest.mark.unit
def test_isolating_the_configuration_adds_only_the_no_system_variable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that isolating the configuration adds only the no system variable."""
    # Arrange
    monkeypatch.setenv("GIT_DIR", "/decoy")

    # Act
    environment = snap.git_environment(isolate_config=True)

    # Assert
    assert [name for name in environment if name.startswith("GIT_")] == [
        "GIT_CONFIG_NOSYSTEM"
    ]
    assert environment["GIT_CONFIG_NOSYSTEM"] == "1"


@pytest.mark.unit
def test_the_base_command_names_the_repository_and_pins_the_pager(
    tmp_path: Path,
) -> None:
    """Show that the base command names the repository and pins the pager."""
    # Act / Assert
    assert snap.git_command(repo=tmp_path) == [
        "git",
        "-C",
        str(tmp_path),
        "-c",
        "core.fsmonitor=false",
        "--no-pager",
    ]


@pytest.mark.unit
def test_lines_arrive_in_order_with_their_newlines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that lines arrive in order with their newlines."""
    # Arrange
    fake_git(tmp_path, monkeypatch, "printf 'one\\ntwo\\nthree'\n")

    # Act / Assert
    with snap.stream_git(repo=tmp_path, args=["log"]) as lines:
        assert list(lines) == [b"one\n", b"two\n", b"three"]


@pytest.mark.unit
def test_the_child_gets_the_base_command_then_the_arguments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the child gets the base command then the arguments."""
    # Arrange
    fake_git(tmp_path, monkeypatch, 'for a in "$@"; do echo "$a"; done\n')

    # Act
    with snap.stream_git(repo=tmp_path, args=["log", "-p"]) as lines:
        seen = [line.decode().strip() for line in lines]

    # Assert
    assert seen == [
        "-C",
        str(tmp_path),
        "-c",
        "core.fsmonitor=false",
        "--no-pager",
        "log",
        "-p",
    ]


@pytest.mark.unit
def test_the_child_environment_has_no_git_variables_unless_isolating(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the child environment has no git variables unless isolating."""
    # Arrange
    monkeypatch.setenv("GIT_DIR", "/decoy")
    fake_git(tmp_path, monkeypatch, "env | grep '^GIT_' || echo none\n")

    with snap.stream_git(repo=tmp_path, args=["x"]) as lines:
        plain = [line.decode().strip() for line in lines]

    # Act
    with snap.stream_git(repo=tmp_path, args=["x"], isolate_config=True) as lines:
        isolated = [line.decode().strip() for line in lines]

    # Assert
    assert plain == ["none"]
    assert isolated == ["GIT_CONFIG_NOSYSTEM=1"]


@pytest.mark.unit
def test_a_large_standard_error_does_not_block_the_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a large standard error does not block the stream."""
    # Arrange
    fake_git(
        tmp_path,
        monkeypatch,
        "head -c 2000000 /dev/zero | tr '\\0' 'e' >&2\necho after\n",
    )

    started = time.monotonic()

    # Act
    with snap.stream_git(repo=tmp_path, args=["x"]) as lines:
        assert list(lines) == [b"after\n"]

    # Assert
    assert time.monotonic() - started < BOUND


@pytest.mark.unit
def test_a_failing_command_raises_when_the_context_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failing command raises when the context ends."""
    # Arrange
    fake_git(tmp_path, monkeypatch, "echo partial\nexit 3\n")

    # Act / Assert
    with (
        pytest.raises(snap.SnapshotError, match="git"),
        snap.stream_git(repo=tmp_path, args=["log"]) as lines,
    ):
        assert list(lines) == [b"partial\n"]


@pytest.mark.unit
def test_leaving_the_context_early_terminates_and_reaps_the_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that leaving the context early terminates and reaps the child."""
    # Arrange
    pid_file = tmp_path / "pid"
    fake_git(
        tmp_path,
        monkeypatch,
        f"echo $$ > '{pid_file}'\necho first\nexec sleep 60\n",
    )

    started = time.monotonic()
    message = "stop"

    # Act / Assert
    with (  # noqa: PT012  # the body must read a line, then leave the context early
        pytest.raises(ValueError, match="stop"),
        snap.stream_git(repo=tmp_path, args=["log"]) as lines,
    ):
        assert next(lines) == b"first\n"
        raise ValueError(message)

    pid = int(pid_file.read_text(encoding="utf-8"))
    deadline = time.monotonic() + BOUND
    gone = False
    while time.monotonic() < deadline and not gone:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            gone = True
        else:
            time.sleep(0.05)
    assert gone
    assert time.monotonic() - started < BOUND
