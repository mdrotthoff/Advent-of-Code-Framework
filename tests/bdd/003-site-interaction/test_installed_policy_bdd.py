"""BDD: the installed request policy (FR-001 to FR-003, FR-023)."""

# Standard libraries
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from aocd.utils import http
from pytest_bdd import parsers, scenarios, then, when

# Local application
from aoc_framework.site import policy
from aoc_framework.site.identity import user_agent
from aoc_framework.site.settings import (
    reload_settings,
    set_contact_email,
    set_request_gap,
)
from tests.support.clocks import FakeSleeper  # pytest-bdd reads annotations at run time
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
)

pytestmark = pytest.mark.bdd

scenarios("installed_policy.feature")


@when(parsers.parse("the owner sets the contact address to {address}"))
def owner_sets_contact(address: str) -> None:
    """When the owner sets the contact address to <address>."""
    set_contact_email(address=address)


@when(parsers.parse("the owner sets the request gap to {seconds:d}"))
def owner_sets_gap(seconds: int) -> None:
    """When the owner sets the request gap to <seconds>."""
    set_request_gap(seconds=seconds)


@when(parsers.parse('the owner edits the settings file to the contact "{address}"'))
def owner_edits(configured_data_dir: Path, address: str) -> None:
    """When the owner edits the settings file to the contact "<address>"."""
    (configured_data_dir / "config.json").write_text(
        f'{{"contact_email": "{address}"}}', encoding="utf-8"
    )


@when("the owner reloads the settings")
def owner_reloads() -> None:
    """When the owner reloads the settings."""
    reload_settings()


@when("the policy is installed again")
def install_again(results: dict[str, Any]) -> None:
    """When the policy is installed again."""
    results["before"] = (http.pool_manager.headers, http.__dict__["_limiter"])
    results["gate"] = policy.install(client=http)
    results["gate_again"] = policy.install(client=http)


@when(parsers.parse("casey makes {count:d} requests in a row"))
def casey_makes_requests_in_a_row(people: dict[str, FakeAccount], count: int) -> None:
    """When casey makes <count> requests in a row."""
    for _ in range(count):
        http.get(
            "https://adventofcode.com/2016/day/6/input", token=people["casey"].token
        )


@then(
    parsers.parse(
        "the last request carried the identification with the contact {address}"
    )
)
def last_carried(fake_advent: FakeAdvent, address: str) -> None:
    """Then the last request carried the identification with the contact <address>."""
    assert fake_advent.user_agents()[-1] == user_agent(contact_email=address)


@then("the waits so far were 2 seconds and 7 seconds")
def waits_so_far(fake_sleeper: FakeSleeper) -> None:
    """Then the waits so far were 2 seconds and 7 seconds."""
    assert fake_sleeper.waits == [2.0, 7.0]


@then("the same gate and the same client hooks remain")
def same_hooks(results: dict[str, Any]) -> None:
    """Then the same gate and the same client hooks remain."""
    assert results["gate"] is results["gate_again"]
    headers, limiter = results["before"]
    assert http.pool_manager.headers is headers
    assert http.__dict__["_limiter"] is limiter
