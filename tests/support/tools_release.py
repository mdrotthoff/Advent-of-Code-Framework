"""Fixtures for the tests of ``tools/release.py``: a tiny project to release.

The project has the same four files the script edits in the real repository
(``src/aoc_framework/_about.py``, ``pyproject.toml``, ``uv.lock`` and ``CHANGELOG.md``),
a real lock file made offline by ``uv``, and one commit on the branch ``work``. The
summary file lives outside the repository. Token-like text is always built at run time.
"""

# Standard libraries
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tests.support.tools_snapshot import Kit

__all__ = ["release_project"]

NAME = "demo-framework"
CURRENT = "0.3.0"
PREVIOUS_DATE = "2026-11-28"
ABOUT = f'"""Identity."""\n\nNAME = "{NAME}"\nVERSION = "{CURRENT}"\n'
PYPROJECT = (
    f'[project]\nname = "{NAME}"\nversion = "{CURRENT}"\n'
    'requires-python = ">=3.9"\ndependencies = []\n\n'
    '[tool.demo]\nversion = "9.9.9"\n'
)
CHANGELOG = (
    "# Changelog\n\nAll notable changes to this project are recorded here.\n\n"
    f"## [{CURRENT}] - {PREVIOUS_DATE}\n\n### Added\n- the second thing\n\n"
    "## [0.2.0] - 2026-11-26\n\n### Added\n- the first thing\n"
)
SUMMARY = "### Added\n- a new capability\n\n### Fixed\n- a defect\n"
TRACKED = (
    "src/aoc_framework/_about.py",
    "pyproject.toml",
    "uv.lock",
    "CHANGELOG.md",
)


@dataclass(frozen=True)
class Project:
    """The temporary repository and the summary file of one release run."""

    repo: Path
    summary: Path

    def read(self, name: str) -> str:
        """Return the text of the tracked file ``name``."""
        return (self.repo / name).read_text(encoding="utf-8")

    def snapshot(self) -> dict[str, bytes]:
        """Return the bytes of every file outside ``.git`` and ``.venv``."""
        return {
            str(path.relative_to(self.repo)): path.read_bytes()
            for path in sorted(self.repo.rglob("*"))
            if path.is_file()
            and ".git" not in path.relative_to(self.repo).parts
            and ".venv" not in path.relative_to(self.repo).parts
        }

    def leftovers(self) -> list[str]:
        """Return temporary files the script left behind."""
        return sorted(
            str(path.relative_to(self.repo))
            for path in self.repo.rglob("*")
            if path.is_file() and path.suffix in {".tmp", ".partial"}
        )


@pytest.fixture(name="project")
def release_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kit: Kit
) -> Project:
    """Build the temporary repository, its lock file and its first commit."""
    if shutil.which("uv") is None:
        pytest.skip("uv is not on PATH")
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)

    repo = tmp_path / "repo"
    repo.mkdir()
    kit.git(repo, "init", "-q", "-b", "work")
    kit.git(repo, "config", "user.name", "Test Author")
    kit.git(repo, "config", "user.email", "author@example.org")
    kit.write(repo / ".gitignore", ".venv/\nlocal/\n")
    kit.write(repo / "src" / "aoc_framework" / "_about.py", ABOUT)
    kit.write(repo / "pyproject.toml", PYPROJECT)
    kit.write(repo / "CHANGELOG.md", CHANGELOG)
    subprocess.run(
        ["uv", "lock", "--offline"],  # noqa: S607  # uv is found on PATH
        cwd=repo,
        check=True,
        capture_output=True,
    )
    kit.git(repo, "add", "-A")
    kit.git(repo, "commit", "-q", "-m", "first")
    summary = kit.write(tmp_path / "summary.md", SUMMARY)
    return Project(repo=repo, summary=summary)
