"""BDD: a too-soon reply is waited out within a limit (US3; FR-011, FR-012)."""

# Standard libraries
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import parsers, scenarios, then, when

# Local application
from aoc_framework.site.errors import InvalidSettingError
from aoc_framework.site.settings import set_wait_limit, wait_limit_for
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("too_soon.feature")


@when(parsers.parse("the owner tries to set the wait limit of {name} to {value:d}"))
def try_to_set(
    users: dict[str, AocUser], results: dict[str, Any], name: str, value: int
) -> None:
    """When the owner tries to set the wait limit of <name> to <value>."""
    users[name].puzzle(year=2016, day=6)
    try:
        set_wait_limit(name=name, seconds=value)
        results["change_error"] = None
    except InvalidSettingError as error:
        results["change_error"] = error


@then(parsers.parse("casey waited {seconds:d} seconds once"))
def waited_once(sleeps: list[float], seconds: int) -> None:
    """Then casey waited <seconds> seconds once."""
    assert sleeps == [float(seconds)]


@then("no waiting happened")
def no_waiting(sleeps: list[float]) -> None:
    """Then no waiting happened."""
    assert sleeps == []


@then(parsers.parse("the log says the submission is waiting {seconds:d} seconds"))
def log_says_waiting(caplog: pytest.LogCaptureFixture, seconds: int) -> None:
    """Then the log says the submission is waiting <seconds> seconds."""
    messages = [
        r.getMessage()
        for r in caplog.records
        if r.name == "aoc_framework.cache.puzzle" and "waiting" in r.getMessage()
    ]
    assert len(messages) == 1
    assert f"waiting {seconds} seconds" in messages[0]
    assert "12345" not in messages[0]


@then(
    parsers.parse(
        "the error carries the remaining wait {remaining:d} seconds "
        "and the limit {limit:d} seconds"
    )
)
def error_carries(results: dict[str, Any], remaining: int, limit: int) -> None:
    """Then the error carries the remaining wait and the limit in seconds."""
    error = results["error"]
    assert (error.remaining, error.limit) == (remaining, limit)


@then("the change is refused")
def change_refused(results: dict[str, Any]) -> None:
    """Then the change is refused."""
    assert isinstance(results["change_error"], InvalidSettingError)


@then(parsers.parse("casey's limit is still {seconds:d} seconds"))
def limit_unchanged(seconds: int) -> None:
    """Then casey's limit is still <seconds> seconds."""
    assert wait_limit_for(name="casey") == float(seconds)


@then("no real time was spent waiting")
def no_real_time(results: dict[str, Any]) -> None:
    """Then no real time was spent waiting."""
    assert results["real_seconds"] < 5  # the 91 seconds waited were only pretended
