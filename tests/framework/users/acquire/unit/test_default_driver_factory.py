"""Unit tests for the real-browser factory with a fake ``selenium`` (FR-011, FR-014)."""

import ast
import sys
import types
from pathlib import Path

import pytest

from framework.users import acquire
from framework.users.acquire import BrowserGoneError, default_driver_factory
from framework.users.errors import BrowserStartError


class FakeWebDriverError(Exception):
    """Stands in for Selenium's ``WebDriverException``."""


class FakeOptions:
    """Stands in for Selenium's Firefox options: nothing set, so no profile or flags."""

    def __init__(self) -> None:
        """Start with no arguments and no profile."""
        self.arguments: list[str] = []
        self.profile = None


class FakeFirefox:
    """Stands in for Selenium's Firefox driver."""

    started: list[FakeFirefox] = []  # noqa: RUF012  # reset by the fixture
    fail_with: Exception | None = None

    def __init__(self, **keywords: object) -> None:
        """Record how the browser was started, or fail like a missing browser."""
        if FakeFirefox.fail_with is not None:
            raise FakeWebDriverError(str(FakeFirefox.fail_with))
        self.keywords = keywords
        self.visited: list[str] = []
        self.quit_calls = 0
        self.cookie_error: Exception | None = None
        FakeFirefox.started.append(self)

    def get(self, url: str) -> None:
        """Record a page load."""
        self.visited.append(url)

    def get_cookie(self, name: str) -> dict[str, str] | None:
        """Return a cookie, or fail like a closed window."""
        if self.cookie_error is not None:
            raise self.cookie_error
        return {"name": name, "value": "made-up"}

    def quit(self) -> None:
        """Record that the browser was closed."""
        self.quit_calls += 1


def make_module(name: str, **attributes: object) -> types.ModuleType:
    """Build a module object holding ``attributes``."""
    module = types.ModuleType(name)
    vars(module).update(attributes)
    return module


@pytest.fixture(autouse=True)
def fake_selenium(monkeypatch: pytest.MonkeyPatch) -> None:
    """Install a fake ``selenium`` so no real browser or driver is ever needed."""
    FakeFirefox.started = []
    FakeFirefox.fail_with = None
    exceptions = make_module(
        "selenium.common.exceptions", WebDriverException=FakeWebDriverError
    )
    common = make_module("selenium.common", exceptions=exceptions)
    webdriver = make_module(
        "selenium.webdriver", Firefox=FakeFirefox, FirefoxOptions=FakeOptions
    )
    selenium = make_module("selenium", webdriver=webdriver, common=common)
    for module in (selenium, webdriver, common, exceptions):
        monkeypatch.setitem(sys.modules, module.__name__, module)


@pytest.mark.unit
def test_firefox_starts_with_default_options_so_the_profile_is_fresh() -> None:
    default_driver_factory()

    (browser,) = FakeFirefox.started
    assert list(browser.keywords) == ["options"]
    options = browser.keywords["options"]
    assert isinstance(options, FakeOptions)
    assert options.profile is None
    assert options.arguments == []  # not headless, no profile directory


@pytest.mark.unit
def test_a_start_failure_is_a_clear_browser_start_error() -> None:
    FakeFirefox.fail_with = RuntimeError("geckodriver not found")

    with pytest.raises(BrowserStartError) as raised:
        default_driver_factory()

    assert "geckodriver not found" in str(raised.value)


@pytest.mark.unit
def test_the_session_passes_calls_through() -> None:
    session = default_driver_factory()

    session.get("https://example.invalid/login")
    cookie = session.get_cookie("session")
    session.quit()

    (browser,) = FakeFirefox.started
    assert browser.visited == ["https://example.invalid/login"]
    assert cookie == {"name": "session", "value": "made-up"}
    assert browser.quit_calls == 1


@pytest.mark.unit
def test_a_browser_error_while_reading_the_cookie_means_the_window_is_gone() -> None:
    session = default_driver_factory()
    (browser,) = FakeFirefox.started
    browser.cookie_error = FakeWebDriverError("no such window")

    with pytest.raises(BrowserGoneError):
        session.get_cookie("session")


@pytest.mark.unit
def test_other_errors_while_reading_the_cookie_are_not_hidden() -> None:
    session = default_driver_factory()
    (browser,) = FakeFirefox.started
    browser.cookie_error = KeyError("unrelated")

    with pytest.raises(KeyError):
        session.get_cookie("session")


@pytest.mark.unit
def test_selenium_is_imported_only_inside_the_default_driver_factory() -> None:
    source = Path(acquire.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    factory = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "default_driver_factory"
    )
    inside = {id(node) for node in ast.walk(factory)}

    def names_selenium(node: ast.AST) -> bool:
        if isinstance(node, ast.Import):
            return any(alias.name.split(".")[0] == "selenium" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            return (node.module or "").split(".")[0] == "selenium"
        return False

    imports = [node for node in ast.walk(tree) if names_selenium(node)]
    assert imports
    assert all(id(node) in inside for node in imports)
