"""Unit tests: no token-like text is tracked in ``tests/`` or ``tools/`` (SC-009).

The three scan patterns of the snapshot script are built here without literals, so
this file never matches itself, and applied to every tracked file under the two folders.
"""

import re

import pytest

HEX = "[0-9a-fA-F]"
COOKIE = re.compile("session=" + HEX + "{20,}")
GITLAB = re.compile("glpat-" + "[A-Za-z0-9_-]" + "{10,}")
LONG_HEX = re.compile("(?<!sha256:)" + HEX + "{64,}")
FOLDERS = ("tests/", "tools/")


def findings(*, texts: dict[str, str]) -> list[str]:
    """Return ``file:line: pattern`` for every token-like text in the folders."""
    found = []
    for name, text in sorted(texts.items()):
        if not name.startswith(FOLDERS):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in (
                ("cookie", COOKIE),
                ("GitLab", GITLAB),
                ("hex", LONG_HEX),
            ):
                if pattern.search(line):
                    found.append(f"{name}:{number}: {label}")
    return found


@pytest.mark.unit
def test_no_tracked_test_or_tool_file_holds_token_like_text(
    tracked_text_files: dict[str, str],
) -> None:
    folders = [name for name in tracked_text_files if name.startswith(FOLDERS)]

    assert len(folders) >= 200
    assert findings(texts=tracked_text_files) == []


@pytest.mark.unit
def test_the_check_sees_each_kind_of_token_like_text() -> None:
    texts = {
        "tests/a.py": "x = '" + "session=" + "ab" * 10 + "'\n",
        "tools/b.py": "y = '" + "glpat-" + "z" * 10 + "'\n",
        "tests/c.txt": "z" * 3 + "0123456789abcdef" * 4 + "\n",
        "docs/ignored.md": "session=" + "ab" * 10 + "\n",
    }

    assert findings(texts=texts) == [
        "tests/a.py:1: cookie",
        "tests/c.txt:1: hex",
        "tools/b.py:1: GitLab",
    ]


@pytest.mark.unit
def test_a_lock_file_hash_is_not_token_like_text() -> None:
    assert findings(texts={"tests/lock.txt": "sha256:" + "a" * 64 + "\n"}) == []
