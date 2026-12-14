"""Unit tests: the real audit data file, ``tools/history_audit.toml``, stays valid.

The tests read the committed file only. They never run the audit on the history: a
shallow CI clone has no remote-tracking branches and a truncated history, so every
entry would look stale (the owner runs the audit locally, see the history-audit
contract).
"""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit

DATA_FILE = Path(__file__).resolve().parents[2] / "tools" / "history_audit.toml"
EXACT_KINDS = (audit.TOKEN, audit.SECRET, audit.PUZZLE)


@pytest.fixture(scope="module")
def data() -> audit.DataFile:
    """Return the real data file, loaded by the audit's own loader."""
    return audit.load_data_file(path=DATA_FILE)


@pytest.mark.infrastructure
def test_the_real_file_is_valid_and_lists_the_private_terms(
    data: audit.DataFile,
) -> None:
    """Show that the real file is valid and lists the private terms."""
    # Act / Assert
    assert len(data.terms) >= 1
    assert all(term.strip() for term in data.terms)


@pytest.mark.infrastructure
def test_every_reason_is_a_sentence(data: audit.DataFile) -> None:
    """Show that every reason is a sentence."""
    # Act / Assert
    for entry in data.entries:
        words = entry.reason.split()
        assert len(words) >= 3, entry.path
        assert entry.reason[0].isupper(), entry.path
        assert entry.reason.endswith("."), entry.path


@pytest.mark.infrastructure
def test_every_kind_is_known_and_no_two_entries_are_identical(
    data: audit.DataFile,
) -> None:
    """Show that every kind is known and no two entries are identical."""
    # Arrange
    pairs = [(entry.kind, entry.path) for entry in data.entries]

    # Act / Assert
    assert all(kind in audit.KINDS for kind, _path in pairs)
    assert len(pairs) == len(set(pairs))


@pytest.mark.infrastructure
def test_an_entry_of_an_exact_kind_has_one_path_and_a_ceiling(
    data: audit.DataFile,
) -> None:
    """Show that an entry of an exact kind has one path and a ceiling."""
    # Act / Assert
    for entry in data.entries:
        if entry.kind in EXACT_KINDS:
            assert not any(char in entry.path for char in audit.WILDCARDS), entry.path
            assert isinstance(entry.max_occurrences, int), entry.path
            assert entry.max_occurrences >= 1, entry.path


@pytest.mark.infrastructure
def test_no_private_term_pattern_with_a_wildcard_matches_a_probe_path(
    data: audit.DataFile,
) -> None:
    """Show that no private term pattern with a wildcard matches a probe path."""
    # Act / Assert
    for entry in data.entries:
        if entry.kind == audit.PRIVATE and any(
            c in entry.path for c in audit.WILDCARDS
        ):
            assert not [
                probe
                for probe in audit.PROBE_PATHS
                if audit.path_matches(pattern=entry.path, path=probe)
            ], entry.path


@pytest.mark.infrastructure
def test_a_puzzle_material_reason_says_the_owner_read_the_file(
    data: audit.DataFile,
) -> None:
    """Show that a puzzle material reason says the owner read the file."""
    # Act / Assert
    for entry in data.entries:
        if entry.kind == audit.PUZZLE:
            assert "read" in entry.reason.lower(), entry.path


@pytest.mark.infrastructure
def test_no_entry_accepts_the_framework_source_for_private_terms(
    data: audit.DataFile,
) -> None:
    """Show that no entry accepts the framework source for private terms."""
    # Arrange
    probe = "src/aoc_framework/anything.py"

    # Act / Assert
    for entry in data.entries:
        assert not (
            entry.kind == audit.PRIVATE
            and audit.path_matches(pattern=entry.path, path=probe)
        ), entry.path
