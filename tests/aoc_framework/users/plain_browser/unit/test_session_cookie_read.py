"""Unit tests: only the Advent of Code session cookie is ever read (FR-014, FR-021)."""

import sqlite3
import stat
import tempfile
from pathlib import Path

import pytest

from aoc_framework.users.plain_browser import read_session_cookie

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
def test_a_database_locked_exclusively_by_firefox_is_still_read(
    tmp_path: Path, cookie_db
):
    # Firefox keeps its cookie database in exclusive mode while it runs, so a direct
    # read fails with "database is locked" (UAT-21); a copy has no such lock.
    path = cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("PRAGMA locking_mode=EXCLUSIVE")
    holder.execute("BEGIN EXCLUSIVE")
    try:
        direct = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
        try:
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                direct.execute("SELECT 1 FROM moz_cookies")
        finally:
            direct.close()
        assert read_session_cookie(profile=tmp_path) == SESSION
    finally:
        holder.execute("ROLLBACK")
        holder.close()


@pytest.mark.unit
def test_a_cookie_that_only_the_write_ahead_log_holds_is_found(tmp_path: Path):
    path = tmp_path / "cookies.sqlite"
    writer = sqlite3.connect(path, isolation_level=None)
    writer.execute("PRAGMA journal_mode=WAL")
    writer.execute("PRAGMA wal_autocheckpoint=0")  # keep everything in the log
    writer.execute(
        "CREATE TABLE moz_cookies "
        "(name TEXT, value TEXT, host TEXT, lastAccessed INTEGER)"
    )
    writer.execute(
        "INSERT INTO moz_cookies VALUES ('session', ?, '.adventofcode.com', 1)",
        (SESSION,),
    )
    try:
        assert (tmp_path / "cookies.sqlite-wal").stat().st_size > 0
        assert read_session_cookie(profile=tmp_path) == SESSION
    finally:
        writer.close()


@pytest.mark.unit
def test_the_snapshot_folder_is_removed_after_a_read(tmp_path: Path, cookie_db):
    cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    before = set(Path(tempfile.gettempdir()).iterdir())

    read_session_cookie(profile=tmp_path)

    assert set(Path(tempfile.gettempdir()).iterdir()) == before


@pytest.mark.unit
def test_the_snapshot_folder_is_removed_after_a_failed_read(tmp_path: Path):
    (tmp_path / "cookies.sqlite").write_bytes(b"this is not a database" * 100)
    before = set(Path(tempfile.gettempdir()).iterdir())

    assert read_session_cookie(profile=tmp_path) is None

    assert set(Path(tempfile.gettempdir()).iterdir()) == before


@pytest.mark.unit
def test_the_snapshot_is_private(
    tmp_path: Path, cookie_db, monkeypatch: pytest.MonkeyPatch
):
    cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    modes: list[int] = []
    real_connect = sqlite3.connect

    def spy(database, *args, **kwargs):
        modes.append(stat.S_IMODE(Path(database).parent.stat().st_mode))
        return real_connect(database, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", spy)

    read_session_cookie(profile=tmp_path)

    assert modes == [0o700]


@pytest.mark.unit
def test_reading_never_changes_the_files(tmp_path: Path, cookie_db):
    path = cookie_db.write(
        profile=tmp_path, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    wal = tmp_path / "cookies.sqlite-wal"
    wal.write_bytes(b"")  # a log file next to the database, as Firefox leaves one
    before = (path.read_bytes(), wal.read_bytes())

    read_session_cookie(profile=tmp_path)

    assert (path.read_bytes(), wal.read_bytes()) == before
    assert sorted(item.name for item in tmp_path.iterdir()) == [
        "cookies.sqlite",
        "cookies.sqlite-wal",
    ]
