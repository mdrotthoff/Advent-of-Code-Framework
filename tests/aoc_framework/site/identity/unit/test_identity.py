"""Unit tests for the request identification (FR-001, FR-002, FR-012, FR-013)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aoc_framework import _about
from aoc_framework.site import identity
from aoc_framework.site.errors import InvalidSettingError, ProjectIdentityError
from aoc_framework.site.identity import (
    DEFAULT_CONTACT_EMAIL,
    is_valid_contact,
    project_identity,
    user_agent,
)


@pytest.fixture
def demo_package(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the package carry a made-up name and version."""
    monkeypatch.setattr(_about, "NAME", "demo-app")
    monkeypatch.setattr(_about, "VERSION", "1.2.3")


@pytest.mark.unit
@pytest.mark.usefixtures("demo_package")
def test_the_identification_has_name_version_and_contact() -> None:
    assert (
        user_agent(contact_email="me@example.org") == "demo-app/1.2.3 (me@example.org)"
    )


@pytest.mark.unit
@pytest.mark.usefixtures("demo_package")
def test_an_empty_contact_leaves_name_and_version_only() -> None:
    assert user_agent(contact_email="") == "demo-app/1.2.3"


@pytest.mark.unit
@pytest.mark.usefixtures("demo_package")
def test_the_identification_has_no_url_user_name_or_token() -> None:
    text = user_agent(contact_email="me@example.org")

    assert "http" not in text
    assert "://" not in text
    assert text.count("(") == text.count(")") == 1


@pytest.mark.unit
@pytest.mark.usefixtures("demo_package")
def test_name_and_version_come_from_the_package() -> None:
    assert project_identity() == ("demo-app", "1.2.3")


@pytest.mark.unit
def test_a_changed_value_takes_effect_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_about, "VERSION", "1.0.0")
    first = project_identity()
    monkeypatch.setattr(_about, "VERSION", "2.0.0")

    assert (first[1], project_identity()[1]) == ("1.0.0", "2.0.0")


@pytest.mark.unit
def test_the_identity_reads_no_project_file(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    assert project_identity() == (_about.NAME, _about.VERSION)
    assert not hasattr(identity, "find_project_root")


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "version", "field"),
    [
        ("", "1", "name"),
        ("a b", "1", "name"),
        ("demo", "", "version"),
        ("demo", "1 (x)", "version"),
        ("demo", "1\n2", "version"),
    ],
)
def test_an_unsafe_name_or_version_raises_a_clear_error(
    name: str, version: str, field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_about, "NAME", name)
    monkeypatch.setattr(_about, "VERSION", version)

    with pytest.raises(ProjectIdentityError) as raised:
        project_identity()

    assert raised.value.source == "aoc_framework._about"
    assert field in raised.value.reason
    assert "aoc_framework._about" in str(raised.value)


@pytest.mark.unit
def test_an_unsafe_version_stops_the_identification_before_any_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_about, "VERSION", "1 (x)")

    with pytest.raises(ProjectIdentityError):
        user_agent(contact_email="me@example.org")


@pytest.mark.unit
@pytest.mark.usefixtures("demo_package")
def test_an_invalid_contact_is_refused_before_it_can_reach_a_header() -> None:
    with pytest.raises(InvalidSettingError):
        user_agent(contact_email="a b@c.org")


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
def test_the_real_identification_is_the_distribution_name_and_version() -> None:
    assert (
        user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
        == f"{_about.NAME}/{_about.VERSION} (drotthoff@gmail.com)"
    )
    assert _about.NAME == "advent-of-code-framework"
