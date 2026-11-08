"""Unit tests: only the Advent of Code session cookie is ever read (FR-014, FR-021)."""

import sqlite3
from typing import TYPE_CHECKING

import pytest

from framework.users.plain_browser import read_session_cookie

if TYPE_CHECKING:
    from pathlib import Path

SESSION = "5e55105e55105e55"  # made-up value
OTHER = "0th3r0th3r0th3r0"  # made-up value of a cookie that must stay unread


@pytest.mark.unit
def test_the_session_cookie_of_adventofcode_is_returned(tmp_path: Path, cookie_db):
    cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )

    assert read_session_cookie(profile=tmp_path) == SESSION


@pytest.mark.unit
@pytest.mark.parametrize("host", ["adventofcode.com", ".adventofcode.com"])
def test_both_host_spellings_are_accepted(tmp_path: Path, cookie_db, host: str):
    cookie_db.write(profile=tmp_path, cookies=[("session", SESSION, host, 1)])

    assert read_session_cookie(profile=tmp_path) == SESSION


@pytest.mark.unit
def test_cookies_of_other_names_and_other_sites_are_never_returned(
    tmp_path: Path, cookie_db
):
    cookie_db.write(
        profile=tmp_path,
        cookies=[
            ("other", OTHER, ".adventofcode.com", 9),
            ("session", OTHER, ".example.com", 9),
            ("session", OTHER, "www.adventofcode.com", 9),
            ("session", SESSION, ".adventofcode.com", 1),
        ],
    )

    assert read_session_cookie(profile=tmp_path) == SESSION


@pytest.mark.unit
def test_the_most_recently_used_session_cookie_wins(tmp_path: Path, cookie_db):
    cookie_db.write(
        profile=tmp_path,
        cookies=[
            ("session", OTHER, ".adventofcode.com", 1),
            ("session", SESSION, "adventofcode.com", 2),
        ],
    )

    assert read_session_cookie(profile=tmp_path) == SESSION


@pytest.mark.unit
def test_no_matching_cookie_gives_none(tmp_path: Path, cookie_db):
    cookie_db.write(
        profile=tmp_path, cookies=[("other", OTHER, ".adventofcode.com", 1)]
    )

    assert read_session_cookie(profile=tmp_path) is None


@pytest.mark.unit
def test_an_empty_value_counts_as_no_cookie(tmp_path: Path, cookie_db):
    cookie_db.write(profile=tmp_path, cookies=[("session", "", ".adventofcode.com", 1)])

    assert read_session_cookie(profile=tmp_path) is None


@pytest.mark.unit
def test_a_missing_file_gives_none(tmp_path: Path):
    assert read_session_cookie(profile=tmp_path) is None


@pytest.mark.unit
def test_a_file_without_the_table_gives_none(tmp_path: Path):
    with sqlite3.connect(tmp_path / "cookies.sqlite") as connection:
        connection.execute("CREATE TABLE unrelated (x INTEGER)")
    connection.close()

    assert read_session_cookie(profile=tmp_path) is None


@pytest.mark.unit
def test_a_damaged_file_gives_none(tmp_path: Path):
    (tmp_path / "cookies.sqlite").write_bytes(b"this is not a database" * 100)

    assert read_session_cookie(profile=tmp_path) is None


@pytest.mark.unit
def test_a_locked_database_gives_none(tmp_path: Path, cookie_db):
    path = cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    writer = sqlite3.connect(path, isolation_level=None)
    writer.execute("BEGIN EXCLUSIVE")
    try:
        assert read_session_cookie(profile=tmp_path) is None
    finally:
        writer.execute("ROLLBACK")
        writer.close()


@pytest.mark.unit
def test_reading_never_changes_the_file(tmp_path: Path, cookie_db):
    path = cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    before = path.read_bytes()

    read_session_cookie(profile=tmp_path)

    assert path.read_bytes() == before
