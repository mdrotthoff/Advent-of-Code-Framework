"""Guard tests: an aocd upgrade that changes how requests are built fails here."""

# Standard libraries
import importlib.metadata

# Third-party packages
import aocd.models
import aocd.utils
import pytest
from aocd import models, utils
from aocd.utils import HttpClient, http

# Local application
# None

VERIFIED_VERSION = "2.2.1"
URL = "https://adventofcode.com/2016/day/6"


class Stop(Exception):  # noqa: N818  # a signal used to stop a request before the network
    """Raised by the spy limiter so that no request is ever sent."""


class RecordingHeaders(dict):
    """A header mapping that records each ``headers | {...}`` merge."""

    def __init__(self, *args: object, events: list[str]) -> None:
        """Keep the list the events go to."""
        super().__init__(*args)
        self.events = events

    def __or__(self, other: dict[str, object]) -> dict[str, object]:  # type: ignore[override]  # narrower than dict's, on purpose
        """Record the merge, then merge."""
        self.events.append("merge")
        return dict.__or__(self, other)


@pytest.mark.unit
def test_the_installed_aocd_is_the_version_the_design_was_verified_against() -> None:
    """Show that the installed aocd is the version the design was verified against."""
    # Act
    installed = importlib.metadata.version("advent-of-code-data")

    # Assert
    assert installed == VERIFIED_VERSION, (
        f"advent-of-code-data is {installed}, verified against {VERIFIED_VERSION}: "
        "re-verify research R-01, R-02 and R-05 of feature 003 before upgrading"
    )


@pytest.mark.unit
def test_the_client_has_the_parts_the_policy_replaces() -> None:
    """Show that the client has the parts the policy replaces."""
    # Act / Assert
    assert isinstance(http, HttpClient)
    assert hasattr(http.pool_manager, "headers")
    assert "User-Agent" in http.pool_manager.headers
    assert callable(http.get)
    assert callable(http.post)
    assert callable(http._limiter)


@pytest.mark.unit
def test_every_module_uses_the_same_client_object() -> None:
    """Show that every module uses the same client object."""
    # Act / Assert
    assert aocd.models.http is aocd.utils.http


@pytest.mark.unit
@pytest.mark.parametrize("method", ["get", "post"])
def test_a_request_merges_its_headers_and_then_calls_the_limiter(method: str) -> None:
    """Show that a request merges its headers and then calls the limiter."""
    # Arrange
    client = HttpClient()
    events: list[str] = []
    client.pool_manager.headers = RecordingHeaders(
        client.pool_manager.headers, events=events
    )

    def limiter() -> None:
        events.append("limiter")
        raise Stop

    client._limiter = limiter  # type: ignore[method-assign]  # a stand-in client's limiter

    def send() -> None:
        if method == "get":
            client.get(URL, token="made-up-token")
        else:
            client.post(URL, token="made-up-token", fields={})

    # Act / Assert
    with pytest.raises(Stop):
        send()

    # the header is copied before the limiter runs: a change made inside the limiter
    # would reach the request one request late, which is why the policy refreshes the
    # header when the headers are merged
    assert events == ["merge", "limiter"]


@pytest.mark.unit
def test_a_request_without_a_token_uses_the_headers_object_itself() -> None:
    """Show that a request without a token uses the headers object itself."""
    # Arrange
    client = HttpClient()
    seen: list[object] = []
    original = client.pool_manager.headers

    def limiter() -> None:
        seen.append(client.pool_manager.headers)
        raise Stop

    client._limiter = limiter  # type: ignore[method-assign]  # a stand-in client's limiter

    # Act / Assert
    with pytest.raises(Stop):
        client.get(URL)

    assert seen == [original]


@pytest.mark.unit
def test_the_aocd_names_the_submission_flow_relies_on_still_have_their_shape() -> None:
    """Show that the aocd names the submission flow relies on still have their shape."""
    # Act / Assert
    assert isinstance(models.Puzzle.submit_results, property)
    assert callable(models.Puzzle._save_submit_result)
    assert isinstance(models.Puzzle._is_final_day, property)
    assert callable(models.Puzzle.unlock_time)
    assert callable(models.User.get_stats)
    assert callable(models.User.get_stats)
    assert models.NON_ANSWER == ("", b"", None, b"None", "None")
    assert callable(utils.coerce)
    assert utils.AOC_TZ.key == "America/New_York"
    assert callable(models._get_soup)
