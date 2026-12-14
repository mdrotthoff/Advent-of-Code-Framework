"""Integration tests: the user lifecycle on real files, with no leaks (SC-002/006)."""

# Standard libraries
import logging
import stat
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import DuplicateTokenError
from aoc_framework.users.registry import (
    add_user,
    check_token,
    get_user,
    list_users,
    remove_user,
    replace_token,
)
from tests.support.fake_owner import OwnerFake

ALEX_TOKEN = "aaaa1111aaaa1111"
ALEX_NEW_TOKEN = "a2a2a2a2a2a2a2a2"
SAM_TOKEN = "bbbb2222bbbb2222"
TOKENS = (ALEX_TOKEN, ALEX_NEW_TOKEN, SAM_TOKEN)


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def tree_bytes(*, root: Path) -> dict[str, bytes]:
    """Return every file under ``root`` (relative path -> content)."""
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def run_lifecycle(*, directory: Path, owner_of: OwnerFake) -> list[str]:
    """Add, check, list, replace, and remove users, returning every text produced."""
    texts: list[str] = []
    add_user(name="alex", token=ALEX_TOKEN)
    add_user(name="sam", token=SAM_TOKEN)
    texts.append(repr(get_user(name="alex", owner_of=owner_of)))
    texts.append(repr(check_token(name="alex", owner_of=owner_of)))
    texts.append(repr(check_token(name="sam", owner_of=owner_of)))
    texts.append(repr(list_users()))
    try:
        add_user(name="zed", token=SAM_TOKEN)
    except DuplicateTokenError as error:
        texts.append(str(error))
    replace_token(name="alex", token=ALEX_NEW_TOKEN)
    for account_id in ("111", "222"):
        (directory / account_id).mkdir()
        (directory / account_id / "2025_01_input.txt").write_text("x", encoding="utf-8")
    remove_user(name="alex", purge_data=True)
    texts.append(repr(list_users()))
    return texts


@pytest.mark.integration
def test_the_lifecycle_leaves_private_files_and_other_users_untouched(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that the lifecycle leaves private files and other users untouched."""
    # Arrange
    fake_owner_of.owners[ALEX_TOKEN] = "github.octocat.111"
    fake_owner_of.owners[SAM_TOKEN] = "google.sam.222"
    add_user(name="alex", token=ALEX_TOKEN)
    add_user(name="sam", token=SAM_TOKEN)
    check_token(name="alex", owner_of=fake_owner_of)
    check_token(name="sam", owner_of=fake_owner_of)
    for account_id in ("111", "222"):
        (configured_data_dir / account_id).mkdir()
        (configured_data_dir / account_id / "2025_01_input.txt").write_text(
            "x", encoding="utf-8"
        )
    before = tree_bytes(root=configured_data_dir)

    # Act
    replace_token(name="alex", token=ALEX_NEW_TOKEN)

    # Assert
    assert mode_of(configured_data_dir) == 0o700
    assert mode_of(configured_data_dir / "accounts.json") == 0o600
    after_replace = tree_bytes(root=configured_data_dir)
    assert {key for key in after_replace if after_replace[key] != before.get(key)} == {
        "accounts.json"
    }
    remove_user(name="alex")
    assert (configured_data_dir / "111" / "2025_01_input.txt").exists()
    remove_user(name="sam", purge_data=True)
    assert not (configured_data_dir / "222").exists()
    assert (configured_data_dir / "111" / "2025_01_input.txt").exists()
    assert list_users() == []


@pytest.mark.integration
def test_removing_one_user_keeps_the_other_users_entries_byte_for_byte(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that removing one user keeps the other users entries byte for byte."""
    # Arrange
    fake_owner_of.owners[ALEX_TOKEN] = "github.octocat.111"
    fake_owner_of.owners[SAM_TOKEN] = "google.sam.222"
    add_user(name="alex", token=ALEX_TOKEN)
    add_user(name="sam", token=SAM_TOKEN)
    check_token(name="alex", owner_of=fake_owner_of)
    check_token(name="sam", owner_of=fake_owner_of)

    # Act
    remove_user(name="alex")

    # Assert
    summaries = list_users()
    assert [summary.name for summary in summaries] == ["sam"]
    assert get_user(name="sam", owner_of=fake_owner_of).account is not None
    text = (configured_data_dir / "accounts.json").read_text(encoding="utf-8")
    assert SAM_TOKEN in text
    assert ALEX_TOKEN not in text
    assert "octocat" not in text


@pytest.mark.integration
def test_no_full_token_leaks_into_output_logs_files_or_text(
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that no full token leaks into output logs files or text."""
    # Arrange
    fake_owner_of.owners[ALEX_TOKEN] = "github.octocat.111"
    fake_owner_of.owners[SAM_TOKEN] = "google.sam.222"
    caplog.set_level(logging.DEBUG)
    for name in ("aocd", "aocd.models", "aocd.utils"):
        logging.getLogger(name).setLevel(logging.DEBUG)

    # Act
    texts = run_lifecycle(directory=configured_data_dir, owner_of=fake_owner_of)

    # Assert
    captured = capsys.readouterr()
    haystacks = [captured.out, captured.err, caplog.text, *texts]
    haystacks += [
        content.decode(errors="replace")
        for name, content in tree_bytes(root=configured_data_dir).items()
        if name != "accounts.json"
    ]
    for token in TOKENS:
        assert all(token not in text for text in haystacks)


@pytest.mark.integration
def test_the_lifecycle_creates_nothing_in_the_repository(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that the lifecycle creates nothing in the repository."""
    # Arrange
    repository = Path(__file__).resolve().parents[5]
    before = sorted(path.name for path in repository.iterdir())
    fake_owner_of.owners[ALEX_TOKEN] = "github.octocat.111"
    fake_owner_of.owners[SAM_TOKEN] = "google.sam.222"

    # Act
    run_lifecycle(directory=configured_data_dir, owner_of=fake_owner_of)

    # Assert
    assert sorted(path.name for path in repository.iterdir()) == before
