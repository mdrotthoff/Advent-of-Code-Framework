"""Fixtures for the tests of ``tools/history_audit.py``: temporary git repositories.

The setup commands of a fixture run with a controlled environment (every ``GIT_*``
variable removed, the global and system configuration set to the null device, author and
committer dates fixed and increasing, so that ids and order repeat). The audit process
itself runs with ``HOME`` and ``XDG_CONFIG_HOME`` pointing to a temporary folder that
holds a hostile git configuration, so that a pin that is dropped or moved is noticed.
Token-like and private text is always built at run time, never written as a literal.
"""

# Standard libraries
import hashlib
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

__all__ = ["data_file", "folder_repo", "hostile_home", "make_repo"]

HOSTILE_CONFIG = """\
[diff]
\tnoprefix = true
\tmnemonicPrefix = true
\tsuppressBlankEmpty = true
\texternal = /nonexistent/tool
[log]
\tshowSignature = true
\tshowRoot = false
[color]
\tui = always
[core]
\tquotepath = true
\tbigFileThreshold = 1
"""
TERMS = ("acme-secret-host", "Jane Q Example", "jqexample")
FIRST_DAY = 1_700_000_000


def setup_environment(*, tick: int) -> dict[str, str]:
    """Return the environment of one setup git command, with a fixed date."""
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    when = f"{FIRST_DAY + tick * 60} +0000"
    environment.update(
        {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_AUTHOR_NAME": "Test Author",
            "GIT_AUTHOR_EMAIL": "author@example.org",
            "GIT_COMMITTER_NAME": "Test Author",
            "GIT_COMMITTER_EMAIL": "author@example.org",
            "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_DATE": when,
        }
    )
    return environment


@dataclass
class Repo:
    """A temporary repository that fixtures and tests build history in."""

    path: Path
    ticks: int = 0
    commits: list[str] = field(default_factory=list)

    def run(self, *args: str, stdin: bytes | None = None) -> str:
        """Run a setup git command in the repository and return its output."""
        self.ticks += 1
        done = subprocess.run(  # noqa: S603  # fixed test commands
            ["git", "-C", str(self.path), *args],  # noqa: S607  # git is found on PATH
            input=stdin,
            capture_output=True,
            check=True,
            env=setup_environment(tick=self.ticks),
        )
        return done.stdout.decode("utf-8", errors="replace")

    def write(self, name: str, content: str | bytes) -> Path:
        """Write a work-tree file (creating its folder) and return its path."""
        target = self.path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = content.encode("utf-8") if isinstance(content, str) else content
        target.write_bytes(data)
        return target

    def commit(
        self,
        files: dict[str, str | bytes] | None = None,
        *,
        message: str = "change",
        delete: tuple[str, ...] = (),
    ) -> str:
        """Write and delete files, commit everything and return the short id."""
        for name, content in (files or {}).items():
            self.write(name, content)
        for name in delete:
            self.run("rm", "-q", "--", name)
        self.run("add", "-A")
        self.run("commit", "-q", "--allow-empty", "-m", message)
        short = self.run("rev-parse", "--short=12", "HEAD").strip()
        self.commits.append(short)
        return short

    def count(self) -> int:
        """Return the number of commits that git reports for every ref."""
        out = self.run("rev-list", "--branches", "--tags", "--remotes", "--count")
        return int(out.strip() or 0)

    def snapshot(self) -> dict[str, str]:
        """Return the references, the status and a hash of the work tree."""
        files = sorted(
            path
            for path in self.path.rglob("*")
            if path.is_file() and ".git" not in path.relative_to(self.path).parts
        )
        digest = hashlib.sha256()
        for path in files:
            digest.update(str(path.relative_to(self.path)).encode())
            digest.update(path.read_bytes())
        return {
            "refs": self.run("for-each-ref"),
            "status": self.run("status", "--porcelain"),
            "tree": digest.hexdigest(),
        }


@pytest.fixture
def hostile_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point ``HOME`` and ``XDG_CONFIG_HOME`` to a hostile git configuration."""
    home = tmp_path / "hostile-home"
    home.mkdir()
    (home / ".gitconfig").write_text(HOSTILE_CONFIG, encoding="utf-8")
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / "xdg"))
    return home


@pytest.fixture
def make_repo(tmp_path: Path, hostile_home: Path) -> Callable[..., Repo]:
    """Return a factory that creates an empty repository (branch ``main``)."""
    del hostile_home  # the audit and plain git run in the hostile environment
    counter = {"n": 0}

    def factory(name: str = "repo") -> Repo:
        counter["n"] += 1
        path = tmp_path / f"{name}-{counter['n']}"
        path.mkdir()
        repo = Repo(path=path)
        repo.run("init", "-q", "-b", "main")
        return repo

    return factory


@pytest.fixture
def data_file(tmp_path: Path) -> Callable[..., Path]:
    """Return a writer of audit data files with the made-up private terms."""

    def write(*, accepted: str = "", terms: tuple[str, ...] = TERMS) -> Path:
        body = "".join(f'[[private_term]]\ntext = "{term}"\n\n' for term in terms)
        path = tmp_path / "audit-data.toml"
        path.write_text(body + accepted, encoding="utf-8")
        return path

    return write


@pytest.fixture
def folder_repo(tmp_path: Path, hostile_home: Path) -> Repo:
    """Return a ``Repo`` helper for a plain folder (used to run ``git clone`` in it)."""
    del hostile_home
    return Repo(path=tmp_path)
