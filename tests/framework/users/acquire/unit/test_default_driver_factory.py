"""Unit tests for the real-browser factory with a fake ``selenium`` (FR-011, #1)."""

import ast
from pathlib import Path

import pytest

from framework.users import acquire, browser
from framework.users.acquire import BrowserGoneError, default_driver_factory
from framework.users.errors import BrowserStartError


@pytest.fixture(autouse=True)
def world(fake_selenium):
    """Every test here runs against the fake Selenium and an empty PATH."""
    return fake_selenium


@pytest.fixture
def snap_folder(tmp_path, monkeypatch):
    """Point the module's snap locations at a temporary folder."""
    root = tmp_path / "snap"
    monkeypatch.setattr(browser, "SNAP_ROOT", root)
    monkeypatch.setattr(browser, "SNAP_FIREFOX_BINARY", root / "firefox" / "firefox")
    monkeypatch.setattr(browser, "SNAPD", tmp_path / "snapd")
    return root


@pytest.mark.unit
@pytest.mark.usefixtures("snap_folder")
def test_firefox_starts_with_default_options_so_the_profile_is_fresh(world) -> None:
    default_driver_factory()

    (started,) = world.started
    assert sorted(started.keywords) == ["options", "service"]
    options = started.keywords["options"]
    assert options.profile is None
    assert options.arguments == []  # not headless, no profile directory
    assert options.binary_location is None
    assert started.keywords["service"].executable_path is None
    assert world.manager_calls == []


@pytest.mark.unit
def test_an_explicit_binary_and_driver_are_used_without_asking_selenium_manager(
    world, snap_folder, files, isolated_path
) -> None:
    target = files.binary(snap_folder / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)

    default_driver_factory(binary=Path("/my/firefox"), driver=Path("/my/geckodriver"))

    (started,) = world.started
    assert started.keywords["options"].binary_location == "/my/firefox"
    assert started.keywords["service"].executable_path == "/my/geckodriver"
    assert world.manager_calls == []


@pytest.mark.unit
def test_a_launcher_script_on_the_path_is_replaced_by_the_snap_binary(
    world, snap_folder, files, isolated_path
) -> None:
    files.script(isolated_path / "firefox")
    real = files.binary(snap_folder / "firefox" / "firefox")

    default_driver_factory()

    (started,) = world.started
    assert started.keywords["options"].binary_location == str(real)


@pytest.mark.unit
def test_a_snap_driver_on_the_path_is_replaced_by_a_regular_one(
    world, snap_folder, files, isolated_path, capsys
) -> None:
    files.script(isolated_path / "firefox")
    real = files.binary(snap_folder / "firefox" / "firefox")
    target = files.binary(snap_folder / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)

    default_driver_factory()

    (call,) = world.manager_calls
    assert "--skip-driver-in-path" in call
    assert call[call.index("--browser-path") + 1] == str(real)
    (started,) = world.started
    assert started.keywords["service"].executable_path == world.manager_driver
    told = capsys.readouterr().err
    assert "regular geckodriver" in told
    assert "is a snap" in told
    assert "may not be allowed to stop" in told
    assert "cannot be stopped" not in told


@pytest.mark.unit
def test_a_regular_driver_on_the_path_is_left_alone(
    world, files, isolated_path
) -> None:
    files.binary(isolated_path / "geckodriver")

    default_driver_factory()

    assert world.manager_calls == []
    (started,) = world.started
    assert started.keywords["service"].executable_path is None


@pytest.mark.unit
def test_a_start_failure_is_a_clear_browser_start_error(world) -> None:
    world.start_error = RuntimeError("geckodriver not found")

    with pytest.raises(BrowserStartError) as raised:
        default_driver_factory()

    assert "geckodriver not found" in str(raised.value)


@pytest.mark.unit
def test_a_failure_to_obtain_a_driver_is_a_browser_start_error(
    world, snap_folder, files, isolated_path
) -> None:
    target = files.binary(snap_folder / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)
    world.manager_error = world.WebDriverException("no network")

    with pytest.raises(BrowserStartError) as raised:
        default_driver_factory()

    assert "no network" in str(raised.value)
    assert world.started == []


@pytest.mark.unit
def test_a_long_selenium_manager_failure_is_reduced_to_its_cause(  # noqa: PLR0913, PLR0917  # fixtures
    world, snap_folder, files, isolated_path, selenium_manager_blob, caplog
) -> None:
    target = files.binary(snap_folder / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)
    world.manager_error = world.WebDriverException(selenium_manager_blob)
    caplog.set_level("DEBUG", logger="framework.users.acquire")

    with pytest.raises(BrowserStartError) as raised:
        default_driver_factory()

    message = str(raised.value)
    assert "Browser path does not exist: /nonexistent/firefox" in message
    assert "\n" not in message
    for noise in ("Unsuccessful command executed", "--skip-driver-in-path", "code: 65"):
        assert noise not in message
    assert "nothing was stored" in message
    assert "binary=" in message
    assert "Unsuccessful command executed" in str(raised.value.__cause__)
    assert "Unsuccessful command executed" in caplog.text


@pytest.mark.unit
def test_a_multi_line_start_error_is_reduced_to_one_line(world) -> None:
    world.start_error = RuntimeError(
        "Message: binary is not a Firefox executable\nStacktrace:\n  at x\n  at y\n"
    )

    with pytest.raises(BrowserStartError) as raised:
        default_driver_factory()

    message = str(raised.value)
    assert "binary is not a Firefox executable" in message
    assert "Stacktrace" not in message
    assert "\n" not in message


@pytest.mark.unit
def test_the_session_passes_calls_through(world) -> None:
    session = default_driver_factory()

    session.get("https://example.invalid/login")
    cookie = session.get_cookie("session")
    session.quit()

    (started,) = world.started
    assert started.visited == ["https://example.invalid/login"]
    assert cookie == {"name": "session", "value": "made-up"}
    assert started.quit_calls == 1


@pytest.mark.unit
def test_a_browser_error_while_reading_the_cookie_means_the_window_is_gone(
    world,
) -> None:
    session = default_driver_factory()
    (started,) = world.started
    started.cookie_error = world.WebDriverException("no such window")

    with pytest.raises(BrowserGoneError):
        session.get_cookie("session")


@pytest.mark.unit
def test_other_errors_while_reading_the_cookie_are_not_hidden(world) -> None:
    session = default_driver_factory()
    (started,) = world.started
    started.cookie_error = KeyError("unrelated")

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
