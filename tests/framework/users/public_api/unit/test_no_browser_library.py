"""Unit tests: no browser-automation library is used or declared (v1.4.0)."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
FORBIDDEN = "selenium"


@pytest.mark.unit
def test_no_source_file_of_the_users_package_mentions_selenium() -> None:
    offenders = [
        path.name
        for path in sorted((ROOT / "src" / "framework" / "users").glob("*.py"))
        if FORBIDDEN in path.read_text().lower()
    ]

    assert offenders == []
