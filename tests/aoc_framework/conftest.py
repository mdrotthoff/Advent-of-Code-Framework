"""Fixtures shared by every test under ``tests/aoc_framework``.

The autouse ``aocd_state`` fixture keeps each test independent of aocd's
process-wide state (environment variables, module constants, the user memo, and
logger filters), so tests are safe under pytest-xdist and in random order. The
fake owner lookup and the loopback Advent of Code server are used by both the
``users`` and the ``cache`` tests.
"""

import contextlib
import hashlib
import importlib.util
import json
import logging
import os
import re
import sys
import time
import webbrowser
from collections import deque
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from typing import TYPE_CHECKING, Literal, cast

import pytest
import urllib3
from aocd.exceptions import DeadTokenError
from aocd.utils import get_owner, http
from werkzeug.wrappers import Response

from aoc_framework.users import paths
from aoc_framework.users.models import AocUser
from aoc_framework.users.paths import configure_aocd
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.store import AccountStore

if TYPE_CHECKING:
    from collections.abc import (
        Callable,
        Generator,
        Iterator,
        Mapping,
        MutableMapping,
    )
    from pathlib import Path
    from types import ModuleType

    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request

AOCD_ENV_VARS = ("AOCD_DIR", "AOCD_CONFIG_DIR")
FRAMEWORK_ENV_VAR = "AOC_FRAMEWORK_DATA_DIR"
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}
HTTP_OK = 200


def aocd_loggers() -> list[logging.Logger]:
    """Return the ``aocd`` logger and every ``aocd.*`` logger that exists right now."""
    names = {"aocd"}
    names.update(
        name for name in logging.root.manager.loggerDict if name.startswith("aocd.")
    )
    return [logging.getLogger(name) for name in sorted(names)]


@pytest.fixture
def aoc_data_dir(tmp_path: Path) -> Path:
    """Return an empty temporary directory standing in for ``aoc-data/``."""
    path = tmp_path / "aoc-data"
    path.mkdir()
    return path


@pytest.fixture(autouse=True)
def aocd_state() -> Iterator[None]:
    """Save and restore all aocd process-wide state around each test.

    The chosen data folder (the private record of ``configure_aocd`` and the variable
    ``AOC_FRAMEWORK_DATA_DIR``) is cleared at the start, so an exported variable on a
    developer's machine can never change a test, and restored afterwards.
    """
    saved_env = {
        name: os.environ.get(name) for name in (*AOCD_ENV_VARS, FRAMEWORK_ENV_VAR)
    }
    saved_record = paths._CONFIGURED  # noqa: SLF001  # the record is private on purpose
    paths._CONFIGURED = None  # noqa: SLF001
    os.environ.pop(FRAMEWORK_ENV_VAR, None)
    saved_constants = {
        (module_name, constant): getattr(sys.modules[module_name], constant)
        for module_name, constants in AOCD_MODULE_CONSTANTS.items()
        if module_name in sys.modules
        for constant in constants
    }
    models = sys.modules.get("aocd.models")
    saved_memo = getattr(models.User, "_token2id", None) if models else None
    saved_filters = {logger.name: list(logger.filters) for logger in aocd_loggers()}
    yield
    for name, value in saved_env.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value
    paths._CONFIGURED = saved_record  # noqa: SLF001
    for (module_name, constant), value in saved_constants.items():
        setattr(sys.modules[module_name], constant, value)
    if models:
        models.User._token2id = saved_memo  # noqa: SLF001  # restoring upstream class state
    for logger in aocd_loggers():
        logger.filters[:] = saved_filters.get(logger.name, [])
    TOKEN_FILTER.clear()


@pytest.fixture
def no_data_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make "nothing chosen" true: no record, no variable, and not a checkout."""
    monkeypatch.setattr(paths, "_CONFIGURED", None)
    monkeypatch.delenv(FRAMEWORK_ENV_VAR, raising=False)
    monkeypatch.setattr(paths, "find_checkout_root", lambda **_kwargs: None)


USER_AGENT = "User-Agent"
FILE_MODE = 0o600
LIMITER = "_limiter"


@contextlib.contextmanager
def _preserved_client_state() -> Generator[None]:
    """Put aocd's HTTP client back as it was found: header mapping, agent, limiter."""
    pool = http.pool_manager
    saved_headers = cast("MutableMapping[str, str]", pool.headers)
    saved_entries = dict(saved_headers)
    had_limiter = LIMITER in http.__dict__
    saved_limiter = http.__dict__.get(LIMITER)
    try:
        yield
    finally:
        pool.headers = saved_headers
        saved_headers.clear()
        saved_headers.update(saved_entries)
        if had_limiter:
            http.__dict__[LIMITER] = saved_limiter
        else:
            http.__dict__.pop(LIMITER, None)


@pytest.fixture
def preserved_client_state() -> Callable[[], contextlib.AbstractContextManager[None]]:
    """Return the context manager that restores aocd's client state on exit."""
    return _preserved_client_state


@pytest.fixture(autouse=True)
def quiet_policy(request: pytest.FixtureRequest) -> Generator[None]:
    """Give every test a request policy that never waits and never reads a file.

    The policy is installed on aocd's client when the gateway is imported, with the real
    clock and the real settings files. A test that does not ask for ``real_policy``
    runs under a gate with a gap of zero and fixed settings instead, so no test waits
    for real or creates ``config.json`` (SC-009); the client is restored afterwards.
    """
    with _preserved_client_state():
        if "real_policy" not in request.fixturenames:
            from aoc_framework.site import policy  # noqa: PLC0415
            from aoc_framework.site.settings import DEFAULTS  # noqa: PLC0415

            quiet = replace(DEFAULTS, request_gap=0.0)
            policy.install(client=http, settings_source=lambda: quiet)
        yield


class OwnerFake:
    """A stand-in for aocd's owner lookup that never touches the network.

    ``owners`` maps tokens to ``"<provider>.<name>.<id>"`` strings. Unknown tokens raise
    aocd's ``DeadTokenError`` and ``failure`` (when set) is raised for every call.
    """

    def __init__(self) -> None:
        """Start with no known tokens, no failure, and no recorded calls."""
        self.owners: dict[str, str] = {}
        self.failure: Exception | None = None
        self.calls: list[str] = []

    def __call__(self, token: str) -> str:
        """Return the owner string for ``token``, recording the call."""
        self.calls.append(token)
        if self.failure is not None:
            raise self.failure
        if token not in self.owners:
            message = f"the auth token ...{token[-4:]} is dead"
            raise DeadTokenError(message)
        return self.owners[token]


@pytest.fixture
def fake_owner_of() -> OwnerFake:
    """Return an owner lookup that answers from a dictionary the test fills in."""
    return OwnerFake()


@pytest.fixture
def configured_data_dir(aoc_data_dir: Path) -> Path:
    """Point aocd at the temporary ``aoc-data`` folder and return it."""
    return configure_aocd(data_dir=aoc_data_dir)


class LoopbackAdvent:
    """A loopback server standing in for adventofcode.com puzzle-input pages.

    The reply to an input request is chosen by the ``session`` cookie it carries, so a
    test can prove which token each request used. Every request's cookie is recorded.
    """

    def __init__(self, *, server: HTTPServer) -> None:
        """Serve every ``/<year>/day/<day>/input`` page from ``server``."""
        self.inputs: dict[str, str] = {}
        self.owners: dict[str, str] = {}
        self.cookies: list[str | None] = []
        self.requests: list[Request] = []
        self.settings_url = server.url_for("/settings")
        server.expect_request(re.compile(r"/\d+/day/\d+/input")).respond_with_handler(
            self._respond
        )
        server.expect_request("/settings").respond_with_handler(self._settings)

    def _settings(self, request: Request) -> Response:
        """Answer the account page like Advent of Code: the owner, or a dead token."""
        cookie = request.cookies.get("session")
        if cookie in self.owners:
            return Response(self.owners[cookie], status=200)
        return Response("", status=302)

    def owner_of(self, token: str) -> str:
        """Look a token's owner up on the loopback server, like aocd's ``get_owner``."""
        response = urllib3.request(
            "GET",
            self.settings_url,
            headers={"Cookie": f"session={token}"},
            redirect=False,
        )
        if response.status != HTTP_OK:
            message = f"the auth token ...{token[-4:]} is dead"
            raise DeadTokenError(message)
        return response.data.decode()

    def _respond(self, request: Request) -> Response:
        """Answer with the input registered for the request's session cookie."""
        cookie = request.cookies.get("session")
        self.cookies.append(cookie)
        self.requests.append(request)
        if cookie in self.inputs:
            return Response(self.inputs[cookie], status=200)
        return Response("Please log in", status=400)


@pytest.fixture
def loopback_advent(
    httpserver: HTTPServer, monkeypatch: pytest.MonkeyPatch
) -> LoopbackAdvent:
    """Point aocd's puzzle URLs at a loopback server and return its control object."""
    monkeypatch.setattr("aocd.models.URL", httpserver.url_for("/") + "{year}/day/{day}")
    return LoopbackAdvent(server=httpserver)


type State = Literal["initial", "part_one_solved", "solved"]
type Part = Literal["a", "b"]

SITE = "https://adventofcode.com"
VOID_ELEMENTS = frozenset(
    [
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    ]
)
PAGE_PATTERN = re.compile(r"^/(\d+)/day/(\d+)$")
INPUT_PATTERN = re.compile(r"^/(\d+)/day/(\d+)/input$")
ANSWER_PATTERN = re.compile(r"^/(\d+)/day/(\d+)/answer$")
STATS_PATTERN = re.compile(r"^/(\d+)/leaderboard/self$")


@dataclass(frozen=True)
class FakeAccount:
    """A made-up Advent of Code account."""

    name: str
    token: str
    account_id: str
    display_name: str
    stars: int
    provider: str = "github"

    @property
    def owner(self) -> str:
        """The ``provider.name.id`` string the site reports for this account."""
        return f"{self.provider}.{self.name}.{self.account_id}"

    def input_for(self, *, year: int, day: int) -> str:
        """Return this account's (made-up) puzzle input for a day."""
        return (
            f"input of {self.name} {year}-{day:02d}\n{self.account_id}{year}{day:02d}"
        )

    def answer_for(self, *, year: int, day: int, part: Part) -> str:
        """Return this account's (made-up) real answer for a part of a day."""
        suffix = "1" if part == "a" else "2"
        return f"{self.account_id}{year}{day:02d}{suffix}"


@dataclass(frozen=True)
class ExampleData:
    """The example of a puzzle, which is the same for every account."""

    input_data: str
    answer_a: str
    answer_b: str


@dataclass(frozen=True)
class SiteRequest:
    """One request the fake site received."""

    method: str
    path: str
    token: str | None
    user_agent: str | None = None
    at: float = 0.0


@dataclass(frozen=True)
class PostedAnswer:
    """One answer the fake site received for judging."""

    token: str | None
    year: int
    day: int
    part: str
    value: str


@dataclass(frozen=True)
class SiteReply:
    """A canned reply of the fake site to an answer post."""

    status: int
    body: str


_ANSWER_PAGE = (
    "<!DOCTYPE html><html><head><title>Answer</title></head><body><main>"
    "<article><p>{message}</p></article></main></body></html>"
)


class ReplyBuilders:
    """Builds the replies the real site gives to a submitted answer (made-up text)."""

    @staticmethod
    def _page(message: str) -> SiteReply:
        return SiteReply(200, _ANSWER_PAGE.format(message=message))

    def right(self) -> SiteReply:
        """Return the reply to a correct answer."""
        return self._page(
            "That's the right answer!  You are one gold star closer to saving "
            "Christmas."
        )

    def wrong(self, *, hint: Literal["high", "low"] | None = None) -> SiteReply:
        """Return the reply to a wrong answer, with the site's hint when given."""
        lead = "That's not the right answer"
        if hint is not None:
            lead += f"; your answer is too {hint}"
        return self._page(
            f"{lead}.  If you're stuck, make sure you're using the full input data."
        )

    def level(self) -> SiteReply:
        """Return the reply used both for 'already solved' and 'part not open'."""
        return self._page(
            "You don't seem to be solving the right level.  "
            "Did you already complete it? [Return to Day 6]"
        )

    def too_soon(self, *, minutes: int = 0, seconds: int = 0) -> SiteReply:
        """Return the reply that makes the caller wait ``minutes`` and ``seconds``."""
        wait = f"{minutes}m {seconds}s" if minutes else f"{seconds}s"
        return self._page(
            "You gave an answer too recently; you have to wait after submitting an "
            f"answer before trying again.  You have {wait} left to wait. "
            "[Return to Day 6]"
        )

    def unrecognised(self) -> SiteReply:
        """Return a reply that matches none of the site's known wordings."""
        return self._page("Something unexpected happened on the server side.")

    @staticmethod
    def error(status: int) -> SiteReply:
        """Return a reply with an error ``status`` and no article."""
        return SiteReply(status, "Server error")


def _numbers(pattern: re.Pattern[str], path: str) -> tuple[int, ...]:
    """Return the numbers captured from a request path by a route pattern."""
    match = pattern.match(path)
    assert match is not None, path  # the route only matches such paths
    return tuple(int(group) for group in match.groups())


def is_final_day(*, year: int, day: int) -> bool:
    """Say whether a day has a single part, like aocd's own rule."""
    return day == 12 if year >= 2025 else day == 25  # AoC's calendar


class PageBuilders:
    """Builds made-up puzzle pages in the three states an account can see."""

    @staticmethod
    def example(*, year: int, day: int) -> ExampleData:
        """Return the made-up example of a puzzle (identical for every account)."""
        return ExampleData(
            input_data=f"example {year}-{day:02d}\n1 2 3",
            answer_a=f"ex{day:02d}a",
            answer_b=f"ex{day:02d}b",
        )

    def initial(self, account: FakeAccount, *, year: int, day: int) -> str:
        """Return the page as shown before any part is solved."""
        trailer = self._begin(year=year, day=day) + self._form(
            year=year, day=day, level=1
        )
        return self._page(
            account,
            year=year,
            day=day,
            articles=self._article_a(year=year, day=day, account=None),
            trailer=trailer,
        )

    def part_one_solved(self, account: FakeAccount, *, year: int, day: int) -> str:
        """Return the page after part one is solved (part two unlocked)."""
        articles = self._article_a(
            year=year, day=day, account=account
        ) + self._article_b(year=year, day=day, account=None)
        trailer = (
            "<p>The first half of this puzzle is complete! "
            "It provides one gold star: *</p>"
            + self._begin(year=year, day=day)
            + self._form(year=year, day=day, level=2)
        )
        return self._page(
            account, year=year, day=day, articles=articles, trailer=trailer
        )

    def solved(self, account: FakeAccount, *, year: int, day: int) -> str:
        """Return the page after every part of the day is solved."""
        articles = self._article_a(year=year, day=day, account=account)
        if not is_final_day(year=year, day=day):
            articles += self._article_b(year=year, day=day, account=account)
        trailer = (
            "<p>Both parts of this puzzle are complete! "
            "They provide two gold stars: **</p>"
        )
        return self._page(
            account, year=year, day=day, articles=articles, trailer=trailer
        )

    def without_title(self, account: FakeAccount, *, year: int, day: int) -> str:
        """Return an initial page whose title aocd cannot read."""
        page = self.initial(account, year=year, day=day)
        return page.replace(
            f"<title>Day {day} - Advent of Code {year}</title>",
            "<title>Elsewhere</title>",
        )

    def for_state(
        self, state: State, account: FakeAccount, *, year: int, day: int
    ) -> str:
        """Return the page for a state name."""
        return getattr(self, state)(account, year=year, day=day)

    def _article_a(self, *, year: int, day: int, account: FakeAccount | None) -> str:
        example = self.example(year=year, day=day)
        answer = ""
        if account is not None:
            real = account.answer_for(year=year, day=day, part="a")
            answer = f"<p>Your puzzle answer was <code>{real}</code>.</p>"
        return (
            '<article class="day-desc">'
            f"<h2>--- Day {day}: Made-up Puzzle {day} ---</h2>"
            f"<p>Part one text for day {day}.</p><p>For example:</p>"
            f"<pre><code>{example.input_data}</code></pre>"
            "<p>In this example, the answer is "
            f"<code><em>{example.answer_a}</em></code>.</p>"
            f"{answer}</article>"
        )

    def _article_b(self, *, year: int, day: int, account: FakeAccount | None) -> str:
        example = self.example(year=year, day=day)
        answer = ""
        if account is not None:
            real = account.answer_for(year=year, day=day, part="b")
            answer = f"<p>Your puzzle answer was <code>{real}</code>.</p>"
        return (
            '<article class="day-desc">'
            '<h2 id="part2">--- Part Two ---</h2>'
            f"<p>Part two text for day {day}.</p>"
            "<p>Using the same example, the answer is "
            f"<code><em>{example.answer_b}</em></code>.</p>"
            f"{answer}</article>"
        )

    @staticmethod
    def _begin(*, year: int, day: int) -> str:
        link = f'<a href="{year}/day/{day}/input" target="_blank">get your input</a>'
        return f"<p>To begin, {link}.</p>"

    @staticmethod
    def _form(*, year: int, day: int, level: int) -> str:
        return (
            f'<form method="post" action="{year}/day/{day}/answer">'
            f'<input type="hidden" name="level" value="{level}"/>'
            '<ul><li><input type="text" name="answer" autocomplete="off"/></li>'
            '<li><input type="submit" value="[Submit]"/></li></ul></form>'
        )

    @staticmethod
    def _page(
        account: FakeAccount, *, year: int, day: int, articles: str, trailer: str
    ) -> str:
        return (
            "<!DOCTYPE html>\n"
            '<html lang="en-us">\n'
            "<head>\n"
            '<meta charset="utf-8"/>\n'
            f"<title>Day {day} - Advent of Code {year}</title>\n"
            "</head>\n"
            "<body>\n"
            '<header><div><h1 class="title-event">Advent of Code</h1></div>'
            f'<nav><div class="user">{account.display_name} '
            f'<span class="star-count">{account.stars}*</span></div></nav></header>\n'
            '<div id="sidebar"><div id="sidebar-auth">sidebar</div></div>\n'
            f"<main>\n{articles}\n{trailer}\n</main>\n"
            "<footer><p>footer text</p></footer>\n"
            "</body>\n"
            "</html>\n"
        )


class _StrictParser(HTMLParser):
    """Collects the structural facts that ``assert_valid_html`` checks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.counts = {"html": 0, "head": 0, "title": 0, "body": 0}
        self.doctype = False
        self.finished = False

    def handle_decl(self, decl: str) -> None:
        """Note a document type declaration."""
        if decl.lower().startswith("doctype html"):
            self.doctype = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:  # noqa: ARG002
        """Push a non-void element and count the structural ones."""
        assert not self.finished, f"<{tag}> after the document ended"
        if tag in self.counts:
            self.counts[tag] += 1
        if tag not in VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:  # noqa: ARG002
        """Allow the slash form only on void elements."""
        assert tag in VOID_ELEMENTS, f"<{tag}/> is not a void element"

    def handle_endtag(self, tag: str) -> None:
        """Pop the matching element, failing on stray or misnested closes."""
        assert tag not in VOID_ELEMENTS, f"</{tag}> closes a void element"
        assert self.stack, f"stray </{tag}>"
        assert self.stack[-1] == tag, f"</{tag}> closes <{self.stack[-1]}>"
        self.stack.pop()
        if tag == "html":
            self.finished = True

    def handle_data(self, data: str) -> None:
        """Reject text after the document ended."""
        assert not (self.finished and data.strip()), "text after the document"


def valid_html(html: str) -> None:
    """Assert that ``html`` is one well-formed HTML document (strict rules, FR-021)."""
    parser = _StrictParser()
    parser.feed(html)
    parser.close()
    assert parser.doctype, "no document type"
    assert not parser.stack, f"unclosed elements: {parser.stack}"
    assert parser.counts == {"html": 1, "head": 1, "title": 1, "body": 1}, parser.counts


class FakeAdvent:
    """The fake site: pages, inputs, answers, and statistics per account."""

    def __init__(
        self,
        *,
        server: HTTPServer,
        pages: PageBuilders,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Register every route on ``server``; ``clock`` stamps each request."""
        self.clock = clock
        self._script: deque[SiteReply] = deque()
        self._stars: dict[tuple[str, int], int] = {}
        self.posted: list[PostedAnswer] = []
        self._server = server
        self._pages = pages
        self._accounts: dict[str, FakeAccount] = {}
        self._states: dict[tuple[str, int, int], State] = {}
        self._locked: set[tuple[int, int]] = set()
        self.requests: list[SiteRequest] = []
        self.browser_urls: list[str] = []
        self.base = server.url_for("/").rstrip("/")
        server.expect_request(PAGE_PATTERN, method="GET").respond_with_handler(
            self._page
        )
        server.expect_request(INPUT_PATTERN, method="GET").respond_with_handler(
            self._input
        )
        server.expect_request(ANSWER_PATTERN, method="POST").respond_with_handler(
            self._answer
        )
        server.expect_request(STATS_PATTERN, method="GET").respond_with_handler(
            self._stats
        )
        server.expect_request("/settings", method="GET").respond_with_handler(
            self._settings
        )

    def register(self, *accounts: FakeAccount) -> None:
        """Make the site know these accounts (by token)."""
        for account in accounts:
            self._accounts[account.token] = account

    def set_state(
        self, account: FakeAccount, *, year: int, day: int, state: State
    ) -> None:
        """Set what ``account`` sees for a puzzle."""
        self._states[(account.token, year, day)] = state

    def lock(self, *, year: int, day: int) -> None:
        """Make a puzzle's page, input and answer reply 404, as before it opens."""
        self._locked.add((year, day))

    def state(self, account: FakeAccount, *, year: int, day: int) -> State:
        """Return what ``account`` currently sees for a puzzle."""
        return self._states.get((account.token, year, day), "initial")

    def script_answers(self, *replies: SiteReply) -> None:
        """Queue replies for the next answer posts, consumed in order.

        When the queue is empty an answer is judged as before (right or wrong).
        """
        self._script.extend(replies)

    def set_stars(self, account: FakeAccount, *, year: int, stars: int) -> None:
        """Make the statistics page of ``account`` show exactly ``stars`` stars."""
        self._stars[(account.token, year)] = stars

    def user_agents(self) -> list[str | None]:
        """List the ``User-Agent`` of every request, in arrival order."""
        return [r.user_agent for r in self.requests]

    def arrival_times(self) -> list[float]:
        """List the arrival time of every request, in arrival order."""
        return [r.at for r in self.requests]

    def count(self, method: str, path: str) -> int:
        """Count the requests of one method for one path."""
        return sum(1 for r in self.requests if (r.method, r.path) == (method, path))

    def tokens_seen(self, method: str, path: str) -> list[str | None]:
        """List the session tokens that came with the requests for one path."""
        return [r.token for r in self.requests if (r.method, r.path) == (method, path)]

    def owner_of(self, token: str) -> str:
        """Look a token's owner up on the site, with aocd's own ``get_owner``."""
        return get_owner(token)

    def _account(self, request: Request) -> FakeAccount | None:
        token = request.cookies.get("session")
        self.requests.append(
            SiteRequest(
                request.method,
                request.path,
                token,
                request.headers.get("User-Agent"),
                self.clock(),
            )
        )
        return self._accounts.get(token or "")

    def _page(self, request: Request) -> Response:
        account = self._account(request)
        year, day = _numbers(PAGE_PATTERN, request.path)
        if (year, day) in self._locked:
            return Response("Not found", status=404)
        if account is None:
            return Response("Please log in", status=400)
        state = self.state(account, year=year, day=day)
        return Response(
            self._pages.for_state(state, account, year=year, day=day), status=200
        )

    def _input(self, request: Request) -> Response:
        account = self._account(request)
        year, day = _numbers(INPUT_PATTERN, request.path)
        if (year, day) in self._locked:
            return Response("Not found", status=404)
        if account is None:
            return Response("Please log in", status=400)
        return Response(account.input_for(year=year, day=day), status=200)

    def _settings(self, request: Request) -> Response:
        account = self._account(request)
        if account is None:
            return Response("", status=302)
        link = {
            "github": "https://github.com/",
            "reddit": "https://www.reddit.com/u/",
            "twitter": "https://twitter.com/",
        }[account.provider]
        body = (
            "<!DOCTYPE html><html><head><title>Settings</title></head><body><main>"
            f"<p>Anonymous user #<code>0-{account.account_id}-0</code></p>"
            f"<p><span>Link to {link}{account.name}</span></p>"
            "</main></body></html>"
        )
        return Response(body, status=200)

    def _stats(self, request: Request) -> Response:
        account = self._account(request)
        (year,) = _numbers(STATS_PATTERN, request.path)
        if account is None:
            return Response("", status=302)
        stars = self._stars.get((account.token, year))
        if stars == 0:
            return Response(
                "<!DOCTYPE html><html><head><title>Personal stats</title></head>"
                "<body><main><p>You haven't collected any stars... yet.</p>"
                "</main></body></html>",
                status=200,
            )
        if stars is not None:
            line = self._stats_lines(year=year, stars=stars)
        elif year < 2025:  # the format changed in 2025
            line = "  1   00:05:00    100      0   00:10:00     90     10"
        else:
            line = "  1   00:05:00   00:10:00"
        body = (
            "<!DOCTYPE html><html><head><title>Personal stats</title></head>"
            "<body><main><article><p>Personal stats</p>"
            f"<pre>Day   Time\n{line}\n</pre></article>"
            "</main></body></html>"
        )
        return Response(body, status=200)

    @staticmethod
    def _stats_lines(*, year: int, stars: int) -> str:
        """Build the statistics rows that make aocd count exactly ``stars`` stars."""
        both, half = divmod(stars, 2)
        rows = []
        for day in range(1, both + 1):
            if year < 2025:  # the layout changed in 2025
                rows.append(
                    f"{day:>3}   00:05:00    100      0   00:10:00     90     10"
                )
            else:
                rows.append(f"{day:>3}   00:05:00   00:10:00")
        if half:
            day = both + 1
            if year < 2025:
                rows.append(
                    f"{day:>3}   00:05:00    100      0          -      -      -"
                )
            else:
                rows.append(f"{day:>3}   00:05:00          -")
        return "\n".join(rows)

    def _answer(self, request: Request) -> Response:
        account = self._account(request)
        year, day = _numbers(ANSWER_PATTERN, request.path)
        if (year, day) in self._locked:
            return Response("Not found", status=404)
        part: Part = "a" if request.form.get("level") == "1" else "b"
        self.posted.append(
            PostedAnswer(
                request.cookies.get("session"),
                year,
                day,
                part,
                request.form.get("answer", ""),
            )
        )
        if self._script:
            reply = self._script.popleft()
            return Response(reply.body, status=reply.status)
        if account is None:
            return Response("[Log In]", status=200)
        right = request.form.get("answer") == account.answer_for(
            year=year, day=day, part=part
        )
        message = (
            "That's the right answer!" if right else "That's not the right answer."
        )
        if right:
            self.set_state(
                account,
                year=year,
                day=day,
                state="part_one_solved" if part == "a" else "solved",
            )
        body = (
            "<!DOCTYPE html><html><head><title>Answer</title></head><body><main>"
            f"<article><p>{message}</p></article></main></body></html>"
        )
        return Response(body, status=200)


@pytest.fixture
def replies() -> ReplyBuilders:
    """Return the builders of canned replies to a submitted answer."""
    return ReplyBuilders()


@pytest.fixture
def pages() -> PageBuilders:
    """Return the builders of made-up puzzle pages."""
    return PageBuilders()


@pytest.fixture
def account_a() -> FakeAccount:
    """Return the first made-up account."""
    return FakeAccount(
        name="casey",
        token="c4c4c4c4c4c4c4c4",  # made-up value, not a real token
        account_id="1111111",
        display_name="Casey Placeholder",
        stars=12,
    )


@pytest.fixture
def account_b() -> FakeAccount:
    """Return the second made-up account (different id, name, input, answers)."""
    return FakeAccount(
        name="robin",
        token="b0b1b0b1b0b1b0b1",  # made-up value, not a real token
        account_id="2222222",
        display_name="Robin Example",
        stars=3,
        provider="reddit",
    )


@pytest.fixture
def fake_advent(
    httpserver: HTTPServer, pages: PageBuilders, monkeypatch: pytest.MonkeyPatch
) -> FakeAdvent:
    """Start the fake site and point aocd's client at it (all patches undone later)."""
    site = FakeAdvent(server=httpserver, pages=pages)
    monkeypatch.setattr("aocd.models.URL", site.base + "/{year}/day/{day}")

    def rewritten(real: Callable[..., object]) -> Callable[..., object]:
        def call(url: str, *args: object, **kwargs: object) -> object:
            return real(url.replace(SITE, site.base, 1), *args, **kwargs)

        return call

    monkeypatch.setattr(http, "get", rewritten(http.get))
    monkeypatch.setattr(http, "post", rewritten(http.post))
    monkeypatch.setattr(http, "_limiter", lambda: None)

    def record_browser(url: str, *_args: object, **_kwargs: object) -> bool:
        site.browser_urls.append(url)
        return True

    monkeypatch.setattr(webbrowser, "open", record_browser)
    return site


@pytest.fixture
def assert_valid_html() -> Callable[[str], None]:
    """Return the strict HTML well-formedness check."""
    return valid_html


class FakeClock:
    """A monotonic clock that only moves when the test advances it."""

    def __init__(self, *, start: float = 0.0) -> None:
        """Start the clock at ``start`` seconds."""
        self._now = start

    def now(self) -> float:
        """Return the current time in seconds."""
        return self._now

    def advance(self, seconds: float) -> None:
        """Move the clock forward by ``seconds``."""
        self._now += seconds


class FakeSleeper:
    """A waiting function that records each wait and advances a ``FakeClock``."""

    def __init__(self, *, clock: FakeClock) -> None:
        """Wait on ``clock``: every call moves it forward and is recorded."""
        self._clock = clock
        self.waits: list[float] = []

    @property
    def total(self) -> float:
        """The total time waited so far."""
        return sum(self.waits)

    def __call__(self, seconds: float) -> None:
        """Record a wait of ``seconds`` and advance the clock; never sleeps."""
        self.waits.append(seconds)
        self._clock.advance(seconds)


@pytest.fixture
def fake_clock() -> FakeClock:
    """Return a clock at zero that only the test moves."""
    return FakeClock()


@pytest.fixture
def fake_sleeper(fake_clock: FakeClock) -> FakeSleeper:
    """Return a sleeper that records waits and advances ``fake_clock``."""
    return FakeSleeper(clock=fake_clock)


@pytest.fixture
def real_policy(
    request: pytest.FixtureRequest, fake_clock: FakeClock, fake_sleeper: FakeSleeper
):
    """Install the real policy on aocd's client with the fake clock and sleeper.

    The gap and the contact come from the settings files of the test's data folder, as
    in a real run; only time is fake. The fake site stubs the client's limiter, so it is
    set up first and the real limiter is installed over that stub.
    """
    if "fake_advent" in request.fixturenames:
        request.getfixturevalue("fake_advent")
    from aoc_framework.site import policy  # noqa: PLC0415
    from aoc_framework.site.gate import RequestGate  # noqa: PLC0415
    from aoc_framework.site.settings import current_settings  # noqa: PLC0415

    gate = RequestGate(
        gap_provider=lambda: current_settings().request_gap,
        clock=fake_clock.now,
        sleeper=fake_sleeper,
    )
    return policy.install(client=http, gate=gate)


def _write_private_json(path: Path, data: Mapping[str, object]) -> Path:
    """Write ``data`` as JSON, readable by its owner only, and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(FILE_MODE)
    return path


@pytest.fixture
def write_config() -> Callable[..., Path]:
    """Return a function that writes ``config.json`` with the given keys."""

    def write(data_dir: Path, **values: object) -> Path:
        return _write_private_json(data_dir / "config.json", values)

    return write


@pytest.fixture
def write_account() -> Callable[..., Path]:
    """Return a function that adds an account to ``accounts.json`` by hand.

    It writes the file directly, so it does not depend on the store code that later
    slices of the feature change. An entry that exists keeps its token; a new one has
    none.
    """

    def write(
        data_dir: Path,
        name: str,
        account_id: str,
        *,
        wait_limit: object = None,
    ) -> Path:
        path = data_dir / "accounts.json"
        entries = (
            json.loads(path.read_text(encoding="utf-8"))["accounts"]
            if path.exists()
            else {}
        )
        entry = entries.get(name, {"token": ""})
        entry.update(
            {"provider": "github", "account_name": name, "account_id": account_id}
        )
        entry.pop("wait_limit", None)
        if wait_limit is not None:
            entry["wait_limit"] = wait_limit
        entries[name] = entry
        return _write_private_json(path, {"format": 1, "accounts": entries})

    return write


@pytest.fixture
def make_user(configured_data_dir: Path, fake_advent) -> Callable[..., AocUser]:
    """Return a builder of users over a real account store and the fake site."""

    def build(account, *, directory: Path | None = None) -> AocUser:
        fake_advent.register(account)
        accounts = AccountStore(directory=directory or configured_data_dir)
        return AocUser(
            name=account.name,
            token=account.token,
            accounts=accounts,
            owner_of=fake_advent.owner_of,
        )

    return build


@pytest.fixture
def open_puzzle(make_user, account_a):
    """Return a function that builds a puzzle of the first account on the fake site."""

    def build(*, year: int = 2016, day: int = 6):
        return make_user(account_a).puzzle(year=year, day=day)

    return build


@pytest.fixture
def fast_thread_switching() -> Generator[None]:
    """Make Python switch between threads very often, so a missing lock shows up."""
    saved = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        yield
    finally:
        sys.setswitchinterval(saved)


# --- Fixtures for the combined account file (feature 004) ---


@dataclass
class LegacyFiles:
    """The two files of feature 001 in a test's data folder."""

    directory: Path
    written: list[str] = field(default_factory=list)

    @property
    def tokens_path(self) -> Path:
        """Where the old token file lives."""
        return self.directory / "tokens.json"

    @property
    def users_path(self) -> Path:
        """Where the old account file lives."""
        return self.directory / "users.json"

    def write(
        self,
        *,
        tokens: Mapping[str, str] | None = None,
        accounts: Mapping[str, Mapping[str, object]] | None = None,
    ) -> LegacyFiles:
        """Write made-up legacy files; a ``None`` argument writes no such file."""
        for path, data in ((self.tokens_path, tokens), (self.users_path, accounts)):
            if data is None:
                continue
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            path.chmod(0o600)
            self.written.append(path.name)
        return self

    def hashes(self) -> dict[str, str]:
        """Return the SHA-256 of each legacy file that exists (never printed)."""
        return {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (self.tokens_path, self.users_path)
            if path.exists()
        }


@pytest.fixture
def legacy_files(configured_data_dir: Path) -> LegacyFiles:
    """Return a writer for the old token and account files in the data folder."""
    return LegacyFiles(directory=configured_data_dir)


@pytest.fixture
def read_accounts(configured_data_dir: Path) -> Callable[[], dict[str, object]]:
    """Return a function that reads the entries of ``accounts.json`` for assertions."""

    def read() -> dict[str, object]:
        path = configured_data_dir / "accounts.json"
        if not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        assert raw["format"] == 1
        return dict(raw["accounts"])

    return read


@pytest.fixture
def write_accounts(
    configured_data_dir: Path,
) -> Callable[[Mapping[str, Mapping[str, object]]], Path]:
    """Return a function that writes ``accounts.json`` by hand from entries.

    It writes the document directly (owner-only), so seeding or damaging the file does
    not depend on the store code under test.
    """

    def write(entries: Mapping[str, Mapping[str, object]]) -> Path:
        path = configured_data_dir / "accounts.json"
        text = json.dumps({"format": 1, "accounts": entries}, indent=2, sort_keys=True)
        path.write_text(text + "\n", encoding="utf-8")
        path.chmod(0o600)
        return path

    return write


@pytest.fixture(scope="session")
def surface() -> ModuleType:
    """Return the module that introspects the public surface of the framework.

    It is a plain module loaded by path: tests run with ``--import-mode=importlib``, so
    a test cannot import a sibling file by name.
    """
    path = os.path.join(os.path.dirname(__file__), "surface.py")  # noqa: PTH118, PTH120  # Path is type-only here
    spec = importlib.util.spec_from_file_location("framework_surface", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["framework_surface"] = module
    spec.loader.exec_module(module)
    return module
