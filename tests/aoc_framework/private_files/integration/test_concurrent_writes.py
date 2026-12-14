"""Integration test: a reader never sees a partial file while writers replace it."""

from __future__ import annotations

# Standard libraries
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.private_files import write_private_atomic

if TYPE_CHECKING:
    from pathlib import Path

WRITERS = 4
ROUNDS = 40
CONTENTS = ("A" * 200_000, "B" * 200_000)


@pytest.mark.integration
def test_concurrent_replacements_always_leave_one_complete_file(tmp_path: Path) -> None:
    """Show that a reader never sees a partial file while writers replace it."""
    # Arrange
    path = tmp_path / "shared.txt"
    write_private_atomic(path=path, text=CONTENTS[0])
    done = threading.Event()
    seen: list[str] = []
    errors: list[BaseException] = []

    def write(which: int) -> None:
        try:
            for _ in range(ROUNDS):
                write_private_atomic(path=path, text=CONTENTS[which % 2])
        except BaseException as error:  # noqa: BLE001  # reported by the test below
            errors.append(error)

    def read() -> None:
        while not done.is_set():
            seen.append(path.read_text(encoding="utf-8"))

    reader = threading.Thread(target=read)
    writers = [threading.Thread(target=write, args=(n,)) for n in range(WRITERS)]

    # Act
    reader.start()
    for thread in writers:
        thread.start()
    for thread in writers:
        thread.join()
    done.set()
    reader.join()

    # Assert
    assert errors == []
    assert seen
    assert all(content in CONTENTS for content in seen)
    assert path.read_text(encoding="utf-8") in CONTENTS
    assert [item.name for item in tmp_path.iterdir()] == ["shared.txt"]
