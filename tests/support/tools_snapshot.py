"""Fixtures for the tests of ``tools/``: a temporary git repository and its setting.

Everything the snapshot script reads or writes lives under ``tmp_path``: a repository
with a few commits, a fake Claude folder (plans, memory and a decoy credentials file),
a notes file, and a fake ``HOME`` holding a fake ``aoc-data/`` and glab folder with
token-like text that the script must never read or copy. Token-like text is always
built at run time, never written as a literal.
"""

# Standard libraries
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

__all__ = ["run_args", "tools_kit", "workspace"]

NOW = "2026-11-28T12:34:56+00:00"
STAMP = "20261128T123456Z"


def clean_environment() -> dict[str, str]:
    """Return the environment without any ``GIT_*`` variable, git config isolated."""
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["GIT_CONFIG_SYSTEM"] = os.devnull
    return environment


def git(repo: Path, *args: str) -> str:
    """Run ``git`` in ``repo`` with a clean environment and return its output."""
    done = subprocess.run(  # noqa: S603  # fixed test commands
        ["git", "-C", str(repo), *args],  # noqa: S607  # git is found on PATH
        capture_output=True,
        text=True,
        check=True,
        env=clean_environment(),
    )
    return done.stdout


def fake_token() -> str:
    """Return a session-cookie-like text built at run time."""
    return "session=" + "ab12" * 8


@dataclass(frozen=True)
class Workspace:
    """The folders of one snapshot run, all under a temporary directory."""

    root: Path
    repo: Path
    claude_dir: Path
    home: Path
    notes: Path
    out_root: Path
    plan_file: Path
    memory_file: Path

    @property
    def snapshot_name(self) -> str:
        """Return the folder name the fixed ``NOW`` produces."""
        return STAMP


def write(path: Path, text: str) -> Path:
    """Write ``text`` to ``path``, creating its folder, and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Workspace:
    """Build the temporary repository and its fake surroundings."""
    home = tmp_path / "home"
    write(home / "aoc-data" / "accounts.json", '{"x": "' + fake_token() + '"}')
    write(home / ".config" / "glab-cli" / "config.yml", "token: glpat-" + "x" * 20)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("AOC_FRAMEWORK_DATA_DIR", raising=False)
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)

    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "work")
    git(repo, "config", "user.name", "Test Author")
    git(repo, "config", "user.email", "author@example.org")
    write(repo / ".gitignore", "/local/\n")
    write(repo / "README.md", "# repo\n")
    write(repo / "uv.lock", 'hash = "sha256:' + "a" * 64 + '"\n')
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "first")

    claude_dir = tmp_path / "claude"
    plan_file = write(claude_dir / "plans" / "wanted-plan.md", "# the plan\n")
    write(claude_dir / "plans" / "unrelated-plan.md", "# another project\n")
    write(claude_dir / ".credentials.json", '{"t": "' + fake_token() + '"}')
    folder = "-" + str(repo).strip("/").replace("/", "-")
    memory_file = write(
        claude_dir / "projects" / folder / "memory" / "MEMORY.md", "- a memory\n"
    )
    notes = write(
        tmp_path / "notes.md",
        "## decisions\nNext step: plan C8.\n\n## todo\n- [ ] C8\n\n"
        "## gitlab\n!1 merged\n\n## plans\n- " + str(plan_file) + "\n",
    )
    return Workspace(
        root=tmp_path,
        repo=repo,
        claude_dir=claude_dir,
        home=home,
        notes=notes,
        out_root=tmp_path / "out",
        plan_file=plan_file,
        memory_file=memory_file,
    )


@pytest.fixture
def run_args(workspace: Workspace) -> list[str]:
    """Return the arguments of a normal run against ``workspace``."""
    return [
        "--repo",
        str(workspace.repo),
        "--out-root",
        str(workspace.out_root),
        "--claude-dir",
        str(workspace.claude_dir),
        "--notes",
        str(workspace.notes),
        "--now",
        NOW,
    ]


@dataclass(frozen=True)
class Kit:
    """Helpers for tests, which cannot import this module (importlib import mode)."""

    git: Callable[..., str]
    write: Callable[[Path, str], Path]
    fake_token: Callable[[], str]
    now: str = NOW
    stamp: str = STAMP


@pytest.fixture(name="kit")
def tools_kit() -> Kit:
    """Return the helpers of this folder."""
    return Kit(git=git, write=write, fake_token=fake_token)
