"""BDD: the assisted login picks a usable browser and driver (issue #1, FR-011)."""

from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when

from framework.users import browser
from framework.users.acquire import default_driver_factory

pytestmark = pytest.mark.bdd

scenarios("features/browser_choice.feature")

CHOSEN_BINARY = "/my/own/firefox"
CHOSEN_DRIVER = "/my/own/geckodriver"


@pytest.fixture
def snap_folder(tmp_path, monkeypatch):
    """Point the module's snap locations at a temporary folder."""
    root = tmp_path / "snap"
    monkeypatch.setattr(browser, "SNAP_ROOT", root)
    monkeypatch.setattr(browser, "SNAP_FIREFOX_BINARY", root / "firefox" / "firefox")
    monkeypatch.setattr(browser, "SNAPD", tmp_path / "snapd")
    return root


@given("a launcher script called firefox is on the PATH")
def a_launcher_script_is_on_the_path(isolated_path, files) -> None:
    files.script(isolated_path / "firefox")


@given("the real Firefox binary is inside the snap folder")
def the_real_binary_is_in_the_snap_folder(snap_folder, files) -> None:
    files.binary(snap_folder / "firefox" / "firefox")


@given("the geckodriver on the PATH belongs to a snap")
def the_driver_belongs_to_a_snap(isolated_path, snap_folder, files) -> None:
    target = files.binary(snap_folder / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)


@given("obtaining a regular driver fails")
def obtaining_a_regular_driver_fails(fake_selenium) -> None:
    fake_selenium.manager_error = fake_selenium.WebDriverException("no network")


@given("obtaining a regular driver fails with a long Selenium Manager message")
def obtaining_fails_with_a_long_message(fake_selenium, selenium_manager_blob) -> None:
    fake_selenium.manager_error = fake_selenium.WebDriverException(
        selenium_manager_blob
    )


@when("the owner starts the browser")
def the_owner_starts_the_browser(request, capture) -> None:
    request.getfixturevalue("fake_selenium")
    request.getfixturevalue("capsys")  # start capturing before the factory writes
    request.getfixturevalue("snap_folder")
    capture(default_driver_factory)


@when("the owner starts the browser with their own binary and driver")
def the_owner_starts_with_their_own_choice(request, capture) -> None:
    request.getfixturevalue("fake_selenium")
    request.getfixturevalue("snap_folder")
    capture(
        lambda: default_driver_factory(
            binary=Path(CHOSEN_BINARY), driver=Path(CHOSEN_DRIVER)
        )
    )


@then("the browser is started with the real Firefox binary")
def the_browser_uses_the_real_binary(fake_selenium, snap_folder) -> None:
    (started,) = fake_selenium.started
    expected = str(snap_folder / "firefox" / "firefox")
    assert started.keywords["options"].binary_location == expected


@then("a regular geckodriver is obtained and used")
def a_regular_driver_is_obtained_and_used(fake_selenium) -> None:
    (call,) = fake_selenium.manager_calls
    assert "--skip-driver-in-path" in call
    (started,) = fake_selenium.started
    assert started.keywords["service"].executable_path == fake_selenium.manager_driver


@then("the owner is told that a driver is being obtained")
def the_owner_is_told(capsys) -> None:
    told = capsys.readouterr().err
    assert "regular geckodriver" in told
    assert "may not be allowed to stop" in told


@then("the browser is started with the chosen binary and driver")
def the_browser_uses_the_chosen_pair(fake_selenium) -> None:
    (started,) = fake_selenium.started
    assert started.keywords["options"].binary_location == CHOSEN_BINARY
    assert started.keywords["service"].executable_path == CHOSEN_DRIVER


@then("no driver is obtained automatically")
def no_driver_is_obtained(fake_selenium) -> None:
    assert fake_selenium.manager_calls == []
