"""Unit tests for the request identification (FR-001, FR-002)."""

from typing import TYPE_CHECKING

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aoc_framework.site.errors import InvalidSettingError, ProjectIdentityError
from aoc_framework.site.identity import (
    DEFAULT_CONTACT_EMAIL,
    is_valid_contact,
    project_identity,
    user_agent,
)

if TYPE_CHECKING:
    from pathlib import Path

PROJECT = '[project]\nname = "demo-app"\nversion = "1.2.3"\n'


def write_project(folder: Path, text: str = PROJECT) -> Path:
    """Write a ``pyproject.toml`` into ``folder`` and return the folder."""
    (folder / "pyproject.toml").write_text(text, encoding="utf-8")
    return folder


@pytest.mark.unit
def test_the_identification_has_name_version_and_contact(tmp_path: Path) -> None:
    root = write_project(tmp_path)

    assert (
        user_agent(contact_email="me@example.org", root=root)
        == "demo-app/1.2.3 (me@example.org)"
    )


@pytest.mark.unit
def test_an_empty_contact_leaves_name_and_version_only(tmp_path: Path) -> None:
    root = write_project(tmp_path)

    assert user_agent(contact_email="", root=root) == "demo-app/1.2.3"


@pytest.mark.unit
def test_the_identification_has_no_url_user_name_or_token(tmp_path: Path) -> None:
    root = write_project(tmp_path)

    text = user_agent(contact_email="me@example.org", root=root)

    assert "http" not in text
    assert "://" not in text
    assert text.count("(") == text.count(")") == 1


@pytest.mark.unit
def test_name_and_version_come_from_the_project_file(tmp_path: Path) -> None:
    assert project_identity(root=write_project(tmp_path)) == ("demo-app", "1.2.3")


@pytest.mark.unit
@pytest.mark.parametrize(
    "text",
    [
        "",
        "[tool.x]\nname = 1\n",
        '[project]\nversion = "1"\n',
        '[project]\nname = "demo"\n',
        '[project]\nname = 3\nversion = "1"\n',
        '[project]\nname = "a b"\nversion = "1"\n',
        '[project]\nname = "demo"\nversion = "1 (x)"\n',
        '[project]\nname = "demo"\nversion = "1\\n2"\n',
        "not toml [[[",
    ],
)
def test_an_unreadable_project_raises_a_clear_error(tmp_path: Path, text: str) -> None:
    root = write_project(tmp_path, text)

    with pytest.raises(ProjectIdentityError) as raised:
        project_identity(root=root)

    assert "pyproject.toml" in str(raised.value)


@pytest.mark.unit
def test_a_missing_project_file_raises_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(ProjectIdentityError, match=r"pyproject\.toml"):
        project_identity(root=tmp_path)


@pytest.mark.unit
def test_an_invalid_contact_is_refused_before_it_can_reach_a_header(
    tmp_path: Path,
) -> None:
    root = write_project(tmp_path)

    with pytest.raises(InvalidSettingError):
        user_agent(contact_email="a b@c.org", root=root)


@pytest.mark.unit
@pytest.mark.parametrize(
    "address",
    ["", "drotthoff@gmail.com", "a.b+c@sub.example.org", "x_y%z@a-b.co", "u@h.io"],
)
def test_acceptable_contacts(address: str) -> None:
    assert is_valid_contact(address=address)


@pytest.mark.unit
@pytest.mark.parametrize(
    "address",
    [
        " ",
        "no-at-sign",
        "two@@signs.org",
        "a@b@c.org",
        "@example.org",
        "me@",
        "me@nodot",
        "me@.org",
        "me@example.",
        "me@exa mple.org",
        "m e@example.org",
        "me(x)@example.org",
        "me@example.org (x)",
        'me"@example.org',
        "me'@example.org",
        "me,you@example.org",
        "me@example.org\n",
        "me@example.org\x00",
        "me@exa_mple.org",
    ],
)
def test_unacceptable_contacts(address: str) -> None:
    assert not is_valid_contact(address=address)


@pytest.mark.unit
def test_the_default_contact_is_itself_valid_and_the_owners() -> None:
    assert DEFAULT_CONTACT_EMAIL == "drotthoff@gmail.com"
    assert is_valid_contact(address=DEFAULT_CONTACT_EMAIL)


local = st.text(alphabet="abcXYZ019._%+-", min_size=1, max_size=12)
label = st.text(alphabet="abcXYZ019", min_size=1, max_size=8)
domain = st.lists(label, min_size=2, max_size=3).map(".".join)
BAD = " ()\"',\n\t\x00\x7f@"


@pytest.mark.unit
@given(local=local, host=domain)
def test_generated_addresses_of_the_allowed_form_are_valid(
    local: str, host: str
) -> None:
    assert is_valid_contact(address=f"{local}@{host}")


@pytest.mark.unit
@given(local=local, host=domain, bad=st.sampled_from(BAD), at=st.integers(0, 40))
def test_inserting_a_forbidden_character_makes_an_address_invalid(
    local: str, host: str, bad: str, at: int
) -> None:
    address = f"{local}@{host}"
    position = at % (len(address) + 1)
    spoiled = address[:position] + bad + address[position:]

    assert not is_valid_contact(address=spoiled)


@pytest.mark.unit
def test_the_real_project_identification_today() -> None:
    assert (
        user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
        == "advent-of-code/0.1.0 (drotthoff@gmail.com)"
    )
