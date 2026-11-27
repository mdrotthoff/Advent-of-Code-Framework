"""Unit tests for the derived local names (feature 004, FR-002 to FR-006)."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aoc_framework.users.errors import NameNotDerivableError
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.naming import derive_name
from aoc_framework.users.store import validate_name

SUPPORTED = ("github", "google", "twitter", "reddit")


def details(provider: str, name: str, account_id: str = "123456") -> AccountDetails:
    """Build made-up account details."""
    return AccountDetails(provider=provider, account_name=name, account_id=account_id)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("provider", "account_name", "expected"),
    [
        ("github", "mdrotthoff", "github-mdrotthoff"),
        ("google", "David Rotthoff", "google-david-rotthoff"),
        ("reddit", "drotthoff", "reddit-drotthoff"),
        ("twitter", "O'Brien_99", "twitter-o-brien-99"),
        ("github", "José Núñez", "github-jose-nunez"),
        ("github", "ﬁne", "github-fine"),
        ("github", "--a--b--", "github-a-b"),
        ("github", "Bjørn", "github-bjrn"),
        ("github", "a" * 40, "github-" + "a" * 25),
        ("reddit", "a" * 24 + " b", "reddit-" + "a" * 24),
    ],
)
def test_derive_name_folds_the_account_name(
    provider: str, account_name: str, expected: str
) -> None:
    assert derive_name(details=details(provider, account_name)) == expected


@pytest.mark.unit
@pytest.mark.parametrize("account_name", ["!!!", "", "unknown", "李雷", "---"])
def test_an_empty_slug_becomes_account_and_always_takes_the_suffix(
    account_name: str,
) -> None:
    result = derive_name(details=details("github", account_name))

    assert result == "github-account-3456"


@pytest.mark.unit
def test_a_taken_name_gets_the_last_four_digits_of_the_account_id() -> None:
    taken = {"github-octocat"}

    result = derive_name(details=details("github", "octocat", "987654"), taken=taken)

    assert result == "github-octocat-7654"


@pytest.mark.unit
def test_the_suffix_grows_one_digit_at_a_time_until_the_name_is_free() -> None:
    taken = {"github-octocat", "github-octocat-7654"}

    result = derive_name(details=details("github", "octocat", "987654"), taken=taken)

    assert result == "github-octocat-87654"


@pytest.mark.unit
def test_a_short_account_id_uses_all_of_its_digits() -> None:
    result = derive_name(
        details=details("github", "octocat", "12"), taken=["github-octocat"]
    )

    assert result == "github-octocat-12"


@pytest.mark.unit
def test_the_suffix_makes_the_base_shorter_so_the_whole_name_fits() -> None:
    long_base = "github-" + "a" * 25
    result = derive_name(
        details=details("github", "a" * 40, "987654"), taken={long_base}
    )

    assert result == "github-" + "a" * 20 + "-7654"
    assert len(result) == 32


@pytest.mark.unit
def test_a_cut_that_lands_on_a_hyphen_drops_it() -> None:
    result = derive_name(details=details("reddit", "a" * 24 + " b"))

    assert not result.endswith("-")
    assert len(result) == 31


@pytest.mark.unit
@pytest.mark.parametrize("make", [set, list, tuple, frozenset])
def test_taken_may_be_any_collection_of_names(make) -> None:
    taken = make(["github-octocat"])

    result = derive_name(details=details("github", "octocat", "987654"), taken=taken)

    assert result == "github-octocat-7654"


@pytest.mark.unit
@pytest.mark.parametrize("provider", ["unknown", "mastodon", ""])
def test_an_unsupported_provider_raises_name_not_derivable(provider: str) -> None:
    with pytest.raises(NameNotDerivableError):
        derive_name(details=details(provider, "octocat"))


@pytest.mark.unit
def test_exhausting_every_digit_raises_value_error() -> None:
    taken = {"github-octocat", "github-octocat-12"}

    with pytest.raises(ValueError, match="unique"):
        derive_name(details=details("github", "octocat", "12"), taken=taken)


@pytest.mark.unit
def test_repeated_derivation_stays_unique_and_ends_in_value_error() -> None:
    account = details("github", "octocat", "9876543210" * 4)
    names: list[str] = []
    while len(names) < 60:
        try:
            name = derive_name(details=account, taken=names)
        except ValueError:
            break
        assert len(name) <= 32
        names.append(name)

    assert 5 < len(names) < 60
    assert len(set(names)) == len(names)
    with pytest.raises(ValueError, match="unique"):
        derive_name(details=account, taken=names)


ACCOUNT_IDS = st.from_regex(r"[1-9][0-9]{0,11}", fullmatch=True)


@pytest.mark.unit
@settings(deadline=None, max_examples=50)
@given(
    provider=st.sampled_from(SUPPORTED),
    account_name=st.text(max_size=60),
    account_id=ACCOUNT_IDS,
    taken=st.sets(st.text(max_size=34), max_size=5),
)
def test_every_derived_name_is_valid_short_free_and_stable(
    provider: str, account_name: str, account_id: str, taken: set[str]
) -> None:
    account = details(provider, account_name, account_id)

    result = derive_name(details=account, taken=taken)

    validate_name(name=result)
    assert len(result) <= 32
    assert not result.endswith("-")
    assert result.startswith(f"{provider}-")
    assert result not in taken
    assert result == derive_name(details=account, taken=taken)


@pytest.mark.unit
@settings(deadline=None, max_examples=50)
@given(
    provider=st.sampled_from(SUPPORTED),
    account_name=st.text(max_size=60),
    ids=st.lists(ACCOUNT_IDS, min_size=2, max_size=2, unique=True),
)
def test_two_accounts_with_the_same_name_never_get_the_same_local_name(
    provider: str, account_name: str, ids: list[str]
) -> None:
    first = derive_name(details=details(provider, account_name, ids[0]))
    second = derive_name(details=details(provider, account_name, ids[1]), taken={first})

    assert first != second
