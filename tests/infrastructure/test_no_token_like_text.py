"""Unit tests: no token-like text is tracked in ``tests/`` or ``tools/`` (SC-009).

The scan patterns of the snapshot script are built here from pieces, so this file never
matches itself, and applied to every tracked file under the two folders.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
# None

HEX = "[0-9a-fA-F]"
PATTERNS = {
    "cookie": re.compile("session=" + HEX + "{20,}"),
    "GitLab": re.compile("gl(?:pat|cbt|dt|rt)-" + "[A-Za-z0-9_-]" + "{10,}"),
    "GitHub": re.compile("gh[pousr]_" + "[A-Za-z0-9]" + "{20,}"),
    "key": re.compile("-----BEGIN " + "[A-Z ]*PRIVATE KEY" + "-----"),
    "URL": re.compile("://" + r"[^/\s:@]+:[^/\s@]+@"),
    "hex": re.compile('(?<!hash = "sha256:)' + HEX + "{64,}"),
}
FOLDERS = ("tests/", "tools/")
HEX64 = "0123456789abcdef" * 4


def findings(*, texts: dict[str, str]) -> list[str]:
    """Return ``file:line: pattern`` for every token-like text in the folders."""
    found = []
    for name, text in sorted(texts.items()):
        if not name.startswith(FOLDERS):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            found += [
                f"{name}:{number}: {label}"
                for label, pattern in PATTERNS.items()
                if pattern.search(line)
            ]
    return found


@pytest.mark.infrastructure
def test_no_tracked_test_or_tool_file_holds_token_like_text(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that no tracked test or tool file holds token like text."""
    # Arrange
    folders = [name for name in tracked_text_files if name.startswith(FOLDERS)]

    # Act / Assert
    assert len(folders) >= 200
    assert findings(texts=tracked_text_files) == []


@pytest.mark.infrastructure
def test_the_check_sees_each_kind_of_token_like_text() -> None:
    """Show that the check sees each kind of token like text."""
    # Arrange
    texts = {
        "tests/a.py": "x = '" + "session=" + "ab" * 10 + "'\n",
        "tools/b.py": "y = '" + "gl" + "pat-" + "z" * 10 + "'\n",
        "tests/c.txt": "z" * 3 + HEX64 + "\n",
        "tests/d.txt": "gh" + "p_" + "A1" * 10 + "\n",
        "tests/e.txt": "-----BEGIN " + "PRIVATE KEY" + "-----\n",
        "tests/f.txt": "https" + "://" + "user" + ":" + "pass" + "@host/x\n",
        "docs/ignored.md": "session=" + "ab" * 10 + "\n",
    }

    # Act / Assert
    assert findings(texts=texts) == [
        "tests/a.py:1: cookie",
        "tests/c.txt:1: hex",
        "tests/d.txt:1: GitHub",
        "tests/e.txt:1: key",
        "tests/f.txt:1: URL",
        "tools/b.py:1: GitLab",
    ]


@pytest.mark.infrastructure
def test_a_lock_file_entry_is_not_token_like_text() -> None:
    """Show that a lock file entry is not token like text."""
    # Arrange
    entry = 'hash = "sha256:' + "a" * 64 + '"\n'

    # Act / Assert
    assert findings(texts={"tests/lock.txt": entry}) == []


@pytest.mark.infrastructure
def test_a_bare_sha256_prefix_does_not_hide_a_secret() -> None:
    """Show that a bare sha256 prefix does not hide a secret."""
    # Act / Assert
    assert findings(texts={"tests/lock.txt": "sha256:" + "a" * 64 + "\n"}) == [
        "tests/lock.txt:1: hex"
    ]
