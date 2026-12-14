"""Unit tests: the loader of the audit data file and the path patterns.

The messages of a refusal name the entry number and the problem, never the text of a
private term; the terms used here are made up.
"""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit

TERM = "acme-secret-host"
GOOD = f"""\
[[private_term]]
text = "{TERM}"

[[private_term]]
text = "Jane Q Example"

[[accepted]]
kind = "private term"
path = "docs/**"
reason = "authorship"

[[accepted]]
kind = "puzzle material"
path = "src/aoc/y2025/day_01.py"
reason = "the owner read the file: a solution only"
max_occurrences = 2
"""


def load(tmp_path: Path, text: str) -> audit.DataFile:
    """Write ``text`` to a data file and load it."""
    path = tmp_path / "data.toml"
    path.write_text(text, encoding="utf-8")
    return audit.load_data_file(path=path)


def refusal(tmp_path: Path, text: str) -> str:
    """Return the message with which loading ``text`` is refused."""
    with pytest.raises(audit.DataFileError) as caught:
        load(tmp_path, text)
    return str(caught.value)


@pytest.mark.unit
def test_a_valid_file_is_loaded(tmp_path: Path) -> None:
    """Show that a valid file is loaded."""
    # Act
    data = load(tmp_path, GOOD)

    # Assert
    assert data.terms == (TERM, "Jane Q Example")
    assert data.entries == (
        audit.Entry(
            kind=audit.PRIVATE,
            path="docs/**",
            reason="authorship",
            max_occurrences=None,
        ),
        audit.Entry(
            kind=audit.PUZZLE,
            path="src/aoc/y2025/day_01.py",
            reason="the owner read the file: a solution only",
            max_occurrences=2,
        ),
    )


@pytest.mark.unit
def test_a_file_with_only_terms_is_valid(tmp_path: Path) -> None:
    """Show that a file with only terms is valid."""
    # Act
    data = load(tmp_path, f'[[private_term]]\ntext = "{TERM}"\n')

    # Assert
    assert data.entries == ()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("fragment", "expected"),
    [
        ('kind = "nonsense"\npath = "a"\nreason = "r"\nmax_occurrences = 1', "entry 1"),
        ('path = "a"\nreason = "r"\nmax_occurrences = 1', "kind"),
        ('kind = "token-like text"\nreason = "r"\nmax_occurrences = 1', "path"),
        ('kind = "token-like text"\npath = "a"\nmax_occurrences = 1', "reason"),
        (
            'kind = "token-like text"\npath = "a"\nreason = ""\nmax_occurrences = 1',
            "reason",
        ),
        ('kind = "token-like text"\npath = "a"\nreason = "r"', "max_occurrences"),
        (
            'kind = "token-like text"\npath = "a"\nreason = "r"\nmax_occurrences = 0',
            "max_occurrences",
        ),
        (
            'kind = "token-like text"\npath = "a"\nreason = "r"\nmax_occurrences = "2"',
            "max_occurrences",
        ),
        (
            'kind = "token-like text"\npath = "a*"\nreason = "r"\nmax_occurrences = 1',
            "wildcard",
        ),
        (
            (
                'kind = "secret-bearing path"\npath = "a?b"\nreason = "r"\n'
                "max_occurrences = 1"
            ),
            "wildcard",
        ),
        (
            (
                'kind = "puzzle material"\npath = "a[1]"\nreason = "r"\n'
                "max_occurrences = 1"
            ),
            "wildcard",
        ),
        ('kind = "private term"\npath = "*"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "**"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "**/*"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "src/**"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "**/*.json"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "tests/**"\nreason = "r"', "every path"),
        ('kind = "private term"\npath = "a**/c"\nreason = "r"', "whole path component"),
    ],
)
def test_each_refusal_names_the_problem(
    tmp_path: Path, fragment: str, expected: str
) -> None:
    """Show that each refusal names the problem."""
    # Act
    message = refusal(
        tmp_path, f'[[private_term]]\ntext = "{TERM}"\n\n[[accepted]]\n{fragment}\n'
    )

    # Assert
    assert expected in message
    assert TERM not in message


@pytest.mark.unit
def test_two_identical_entries_are_refused(tmp_path: Path) -> None:
    """Show that two identical entries are refused."""
    # Arrange
    entry = 'kind = "private term"\npath = "docs/**"\nreason = "r"\n'
    head = f'[[private_term]]\ntext = "{TERM}"\n\n'
    text = f"{head}[[accepted]]\n{entry}\n[[accepted]]\n{entry}"

    # Act / Assert
    assert "duplicate" in refusal(tmp_path, text)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("terms", "expected"),
    [
        ('text = ""', "text"),
        ('text = "   "', "text"),
        ("", "text"),
    ],
)
def test_a_private_term_must_have_text(
    tmp_path: Path, terms: str, expected: str
) -> None:
    """Show that a private term must have text."""
    # Act / Assert
    assert expected in refusal(tmp_path, f"[[private_term]]\n{terms}\n")


@pytest.mark.unit
def test_two_terms_equal_ignoring_case_are_refused(tmp_path: Path) -> None:
    """Show that two terms equal ignoring case are refused."""
    # Arrange
    text = '[[private_term]]\ntext = "Same"\n\n[[private_term]]\ntext = "SAME"\n'

    # Act
    message = refusal(tmp_path, text)

    # Assert
    assert "term" in message
    assert "Same" not in message
    assert "SAME" not in message


@pytest.mark.unit
def test_invalid_toml_an_unknown_key_and_bad_encoding_are_refused(
    tmp_path: Path,
) -> None:
    """Show that invalid toml an unknown key and bad encoding are refused."""
    # Act / Assert
    assert "TOML" in refusal(tmp_path, "this is = = not toml")
    assert "unknown" in refusal(
        tmp_path, f'stray = 1\n[[private_term]]\ntext = "{TERM}"\n'
    )
    path = tmp_path / "bad.toml"
    path.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(audit.DataFileError, match="UTF-8"):
        audit.load_data_file(path=path)


@pytest.mark.unit
def test_a_missing_file_and_a_directory_are_refused(tmp_path: Path) -> None:
    """Show that a missing file and a directory are refused."""
    # Act / Assert
    with pytest.raises(audit.DataFileError, match="cannot read"):
        audit.load_data_file(path=tmp_path / "missing.toml")
    with pytest.raises(audit.DataFileError, match="cannot read"):
        audit.load_data_file(path=tmp_path)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        ("docs/**", "docs/a", True),
        ("docs/**", "docs/a/b.md", True),
        ("docs/**", "docs", False),
        ("docs/**/x.md", "docs/x.md", True),
        ("docs/**/x.md", "docs/a/x.md", True),
        ("*.md", "README.md", True),
        ("*.md", "docs/a.md", False),
        ("README.md", "docs/README.md", False),
        ("**/*.md", "a.md", True),
        ("**/*.md", "a/b.md", True),
        ("**/.env*", ".env", True),
        ("src/aoc/y*/day_*.py", "src/aoc/y2025/day_01.py", True),
        ("Docs/**", "docs/a", False),
    ],
)
def test_path_patterns_follow_full_match_semantics(
    pattern: str, path: str, expected: bool
) -> None:
    """Show that path patterns follow full match semantics."""
    # Act / Assert
    assert audit.path_matches(pattern=pattern, path=path) is expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "text",
    [
        '[[private_term]]\ntext = "x"\nextra = 1\n',
        f'[[private_term]]\ntext = "{TERM}"\n\n[[accepted]]\nsurprise = 1\n',
        'private_term = 1\n[[accepted]]\nkind = "private term"\n',
    ],
)
def test_unknown_keys_and_wrong_shapes_are_refused(tmp_path: Path, text: str) -> None:
    """Show that unknown keys and wrong shapes are refused."""
    # Act
    message = refusal(tmp_path, text)

    # Assert
    assert TERM not in message
    assert "data file is invalid" in message
