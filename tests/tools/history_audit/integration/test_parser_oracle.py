"""Integration test: the parser agrees with git on generated histories.

An oracle test: for random small histories (adds, edits, deletes, awkward file names,
lines that look like diff headers) the set of ``(commit, path)`` pairs that the audit's
parser reads equals ``git log --name-only``, and the number of added lines it reads
equals the sum of ``git log --numstat``, so an unexpected diff shape cannot
silently drop paths or lines.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, Protocol

# Third-party packages
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

# Local application
from tools import history_audit as audit

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path


class Repo(Protocol):
    """The part of the ``Repo`` fixture helper that this test uses."""

    path: Path

    def run(self, *args: str, stdin: bytes | None = None) -> str:
        """Run a git command in the repository."""

    def commit(
        self,
        files: Mapping[str, str | bytes] | None = None,
        *,
        message: str = "change",
        delete: tuple[str, ...] = (),
    ) -> str:
        """Commit files and return the short id."""


NAMES = (
    "a.txt",
    "dir/b.txt",
    "with space.txt",
    'quo"te.txt',
    "d b/e.txt",
    "café.txt",
    "x/y/z.md",
    "plus+plus.txt",
)
LINES = (
    "plain",
    "+plus start",
    "++double",
    "-minus start",
    "--- header-like",
    "+++ header-like",
    "@@ -1 +1 @@",
    "diff --git a/p b/p",
    "\ttabbed",
    " leading space",
    "",
    "très",
)
content = st.lists(st.sampled_from(LINES), min_size=1, max_size=6).map(
    lambda items: "\n".join(items) + "\n"
)
commit_plan = st.dictionaries(
    st.sampled_from(NAMES), st.one_of(st.none(), content), min_size=1, max_size=4
)
history = st.lists(commit_plan, min_size=1, max_size=5)


def oracle(repo: Repo) -> tuple[set[tuple[str, str]], int]:
    """Return git's ``(commit, path)`` pairs and its count of added lines."""
    ids = repo.run("log", "--abbrev=12", "--format=%h").split()
    pairs: set[tuple[str, str]] = set()
    added = 0
    for commit in ids:
        names = repo.run(
            "diff-tree", "--root", "-r", "--no-commit-id", "--name-only", "-z",
            "--no-renames", commit,
        )  # fmt: skip
        pairs.update((commit, name) for name in names.split("\x00") if name)
        numstat = repo.run(
            "diff-tree", "--root", "-r", "--no-commit-id", "--numstat", "--no-renames",
            commit,
        )  # fmt: skip
        for line in numstat.splitlines():
            count = line.split("\t", 1)[0]
            added += int(count) if count.isdigit() else 0
    return pairs, added


@pytest.mark.integration
@settings(
    max_examples=10,
    deadline=None,
    derandomize=True,
    print_blob=True,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(plans=history)
def test_the_parser_agrees_with_git_on_generated_histories(
    make_repo: Callable[..., Repo], plans: list[dict[str, str | None]]
) -> None:
    """Show that the parser agrees with git on generated histories."""
    # Arrange
    repo = make_repo("oracle")
    for plan in plans:
        files = {name: text for name, text in plan.items() if text is not None}
        removed = tuple(
            name
            for name, text in plan.items()
            if text is None and (repo.path / name).exists()
        )
        repo.commit(files, message="generated", delete=removed)

    events = list(audit.history_events(repo=repo.path))
    pairs: set[tuple[str, str]] = set()
    commit = ""
    added = 0
    for event in events:
        if isinstance(event, audit.CommitStart):
            commit = event.commit
        elif isinstance(event, audit.PathTouched):
            pairs.add((commit, event.path))
        elif isinstance(event, audit.AddedLine):
            added += 1

    # Act
    expected_pairs, expected_added = oracle(repo)

    # Assert
    assert pairs == expected_pairs
    assert added == expected_added
