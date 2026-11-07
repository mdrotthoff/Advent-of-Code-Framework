"""Integration tests: no default or ambient user exists (FR-002, SC-003)."""

import os
import subprocess
import sys
from pathlib import Path
from typing import cast

import pytest

from framework.users.errors import InvalidUserNameError, UnknownUserError
from framework.users.registry import add_user, check_token, get_user

REPO_ROOT = Path(__file__).resolve().parents[5]
AMBIENT_TOKEN = "ambient0ambient0"
USER_TOKEN = "cccc3333cccc3333"
SCRIPT = """
import sys
from framework.users.paths import configure_aocd
from framework.users.registry import add_user, get_user
from framework.users.errors import ExpiredTokenError

configure_aocd(data_dir=__import__("pathlib").Path(sys.argv[1]))
add_user(name="alex", token="cccc3333cccc3333")
user = get_user(name="alex", owner_of=lambda token: 1 / 0 if False else "")
print("selenium" in sys.modules)
"""


@pytest.fixture
def ambient_session(configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Set ``AOC_SESSION`` and leave an aocd ``token`` file, as a default user would."""
    monkeypatch.setenv("AOC_SESSION", AMBIENT_TOKEN)
    (configured_data_dir / "token").write_text(AMBIENT_TOKEN, encoding="utf-8")
    return configured_data_dir


@pytest.mark.integration
@pytest.mark.parametrize("missing", [None, ""])
@pytest.mark.usefixtures("ambient_session")
def test_omitting_the_user_is_an_error_even_with_an_ambient_session(
    loopback_advent,
    missing: str | None,
) -> None:
    add_user(name="alex", token=USER_TOKEN)

    with pytest.raises(UnknownUserError) as raised:
        get_user(name=cast("str", missing))

    assert "alex" in str(raised.value)
    assert AMBIENT_TOKEN not in str(raised.value)
    assert loopback_advent.cookies == []


@pytest.mark.integration
@pytest.mark.usefixtures("ambient_session")
def test_misnaming_the_user_is_an_error_and_never_uses_the_ambient_session(
    loopback_advent,
    fake_owner_of,
) -> None:
    add_user(name="alex", token=USER_TOKEN)

    with pytest.raises(UnknownUserError):
        get_user(name="alexx", owner_of=fake_owner_of)
    with pytest.raises(InvalidUserNameError):
        get_user(name="Alex", owner_of=fake_owner_of)
    with pytest.raises(UnknownUserError):
        check_token(name="ghost", owner_of=fake_owner_of)

    assert loopback_advent.cookies == []
    assert fake_owner_of.calls == []


@pytest.mark.integration
def test_the_default_user_function_is_never_called_and_cache_is_not_read(
    ambient_session: Path,
    loopback_advent,
    fake_owner_of,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def spy() -> None:
        calls.append("default_user")

    monkeypatch.setattr("aocd.models.default_user", spy)
    monkeypatch.setattr("aocd.get_data", spy, raising=False)
    add_user(name="alex", token=USER_TOKEN)
    fake_owner_of.owners[USER_TOKEN] = "github.octocat.111"
    loopback_advent.inputs[USER_TOKEN] = "alex-input\n"
    (ambient_session / "111").mkdir()
    (ambient_session / "111" / "2025_01_input.txt").write_text(
        "stale", encoding="utf-8"
    )

    with pytest.raises(UnknownUserError):
        get_user(name=cast("str", None), owner_of=fake_owner_of)
    data = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    assert calls == []
    assert data.user.token == USER_TOKEN
    assert AMBIENT_TOKEN not in loopback_advent.cookies


@pytest.mark.integration
def test_using_the_registry_never_imports_the_browser_library(tmp_path: Path) -> None:
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    script = SCRIPT.replace(
        'owner_of=lambda token: 1 / 0 if False else ""', 'owner_of=lambda token: ""'
    )

    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", script, str(tmp_path / "aoc-data")],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.split() == ["False"]
