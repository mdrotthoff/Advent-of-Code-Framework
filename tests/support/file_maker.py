"""Small files that stand in for Firefox (used by the browser tests)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["files"]


class FileMaker:
    """Creates the small files that stand in for Firefox."""

    @staticmethod
    def script(path: Path) -> Path:
        """Create an executable shell script (a launcher), like ``/usr/bin/firefox``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"#!/bin/sh\nexec true\n")
        path.chmod(0o755)
        return path

    @staticmethod
    def binary(path: Path) -> Path:
        """Create an executable file that starts like a real program (ELF header)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x7fELF" + b"\x00" * 12)
        path.chmod(0o755)
        return path

    @staticmethod
    def link(path: Path, *, target: Path) -> Path:
        """Create a symbolic link ``path`` pointing at ``target``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path


@pytest.fixture
def files() -> FileMaker:
    """Return a helper that creates launcher scripts, binaries, and links."""
    return FileMaker()
