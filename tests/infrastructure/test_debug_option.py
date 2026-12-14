"""Unit tests for the ``--run-debug`` and ``--run-all`` options of tests/conftest.py.

The plugin hooks are called directly with small stand-ins for the pytest objects,
so no nested pytest session is needed.
"""

from __future__ import annotations

# Standard libraries
from pathlib import Path
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType

TESTS_ROOT = Path("/made-up/repository/tests")
SKIP_REASON = "use --run-debug"


class StubItem:
    """The few attributes of a pytest item that the collection hook reads."""

    def __init__(self, *, mark_names: frozenset[str]) -> None:
        """Create an item under ``tests/tools/x/unit`` carrying ``mark_names``."""
        self.path = TESTS_ROOT / "tools" / "x" / "unit" / "test_x.py"
        self.stash = pytest.Stash()
        self.mark_names = mark_names
        self.added: list[pytest.MarkDecorator] = []

    def iter_markers(self, name: str | None = None) -> list[pytest.Mark]:
        """Return the marks of the item, narrowed to ``name`` when it is given."""
        return [
            getattr(pytest.mark, mark).mark
            for mark in sorted(self.mark_names)
            if name in {None, mark}
        ]

    def add_marker(self, marker: pytest.MarkDecorator) -> None:
        """Record a mark added by the hook."""
        self.added.append(marker)


class StubConfig:
    """The few attributes of a pytest config that the collection hook reads."""

    def __init__(self, *, options: set[str]) -> None:
        """Create a config whose given command-line options are switched on."""
        self.rootpath = TESTS_ROOT.parent
        self.options = options

    def getoption(self, name: str) -> bool:
        """Return whether the option ``name`` was given."""
        return name in self.options


def collect(*, rules: ModuleType, mark_names: set[str], options: set[str]) -> StubItem:
    """Run the collection hook over one stand-in item and return the item."""
    item = StubItem(mark_names=frozenset(mark_names))
    rules.pytest_collection_modifyitems(
        config=cast("pytest.Config", StubConfig(options=options)),
        items=[cast("pytest.Item", item)],
    )
    return item


def skip_reasons(*, item: StubItem) -> list[str]:
    """Return the reasons of the skip marks the hook added to ``item``."""
    return [marker.kwargs["reason"] for marker in item.added if marker.name == "skip"]


class StubParser:
    """Records the options a plugin registers, as ``name -> keyword arguments``."""

    def __init__(self) -> None:
        """Create a parser with no options."""
        self.options: dict[str, dict[str, object]] = {}

    def addoption(self, name: str, **kwargs: object) -> None:
        """Record the option ``name`` with its keyword arguments."""
        self.options[name] = kwargs


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", ["--run-debug", "--run-all"])
def test_pytest_addoption_registers_each_flag_as_a_switch_that_is_off_by_default(
    root_conftest: ModuleType, name: str
) -> None:
    """Both options exist, are switches, and are off unless given."""
    # Arrange
    parser = StubParser()

    # Act
    root_conftest.pytest_addoption(parser=cast("pytest.Parser", parser))

    # Assert
    assert parser.options[name]["action"] == "store_true"
    assert parser.options[name]["default"] is False
    assert parser.options[name]["help"]


@pytest.mark.infrastructure
def test_pytest_collection_modifyitems_debug_test_is_skipped_without_an_option(
    root_conftest: ModuleType,
) -> None:
    """A ``debug`` test is skipped, with the reason that names the option."""
    # Act
    item = collect(rules=root_conftest, mark_names={"unit", "debug"}, options=set())

    # Assert
    assert skip_reasons(item=item) == [SKIP_REASON]


@pytest.mark.infrastructure
@pytest.mark.parametrize("option", ["--run-debug", "--run-all"])
def test_pytest_collection_modifyitems_debug_test_runs_with_either_option(
    root_conftest: ModuleType, option: str
) -> None:
    """``--run-debug`` and ``--run-all`` both let a ``debug`` test run."""
    # Act
    item = collect(rules=root_conftest, mark_names={"unit", "debug"}, options={option})

    # Assert
    assert skip_reasons(item=item) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "mark_names",
    [
        pytest.param({"unit"}, id="plain"),
        pytest.param({"unit", "slow"}, id="slow"),
        pytest.param({"unit", "flaky"}, id="flaky"),
    ],
)
def test_pytest_collection_modifyitems_other_tests_are_never_skipped(
    root_conftest: ModuleType, mark_names: set[str]
) -> None:
    """Only ``debug`` is held back by default; ``slow`` and ``flaky`` still run."""
    # Act
    item = collect(rules=root_conftest, mark_names=mark_names, options=set())

    # Assert
    assert skip_reasons(item=item) == []
