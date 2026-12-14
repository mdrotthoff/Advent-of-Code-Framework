"""Infrastructure tests: shared test support is defined once and registered (B006).

The scanner (``support_scanner.py``) is tested on made-up trees; the last test runs it
on the real repository. Rules: fixture modules of ``tests/support`` list their fixtures
in ``__all__``, step modules have none, no step module imports a conftest, a fixture is
defined in one place, a conftest registers one definition per step text, star imports
carry ``# noqa: F403``, and the autouse isolation fixtures are all registered.
"""

from __future__ import annotations

# Standard libraries
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType

REPOSITORY = Path(__file__).resolve().parents[2]
FIXTURE = "import pytest\n\n\n@pytest.fixture\ndef {name}() -> int:\n    return 1\n"
AUTOUSE = (
    "import pytest\n\n\n@pytest.fixture(autouse=True)\ndef {name}() -> None:\n"
    "    pass\n"
)
STEP = (
    "from pytest_bdd import {kind}, parsers\n\n\n"
    '@{kind}(parsers.parse("{text}"))\ndef {name}() -> None:\n    pass\n'
)


def write(*, root: Path, relative: str, text: str) -> None:
    """Write ``text`` to ``relative`` under ``root``, creating its folders."""
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def fixture_module(
    *, names: tuple[str, ...], listed: tuple[str, ...] | None = None
) -> str:
    """Return a fixture module of ``names`` that lists ``listed`` in ``__all__``."""
    body = "\n\n".join(
        FIXTURE.replace("import pytest\n\n\n", "").format(name=n) for n in names
    )
    shown = names if listed is None else listed
    return f"import pytest\n\n__all__ = {list(shown)!r}\n\n\n{body}"


def step_module(
    *, steps: tuple[tuple[str, str, str], ...], all_names: bool = False
) -> str:
    """Return a step module with ``(kind, text, function name)`` steps."""
    head = "from pytest_bdd import given, parsers, then, when\n\n"
    head += "__all__ = []\n\n" if all_names else "\n"
    body = "\n\n".join(
        f'@{kind}(parsers.parse("{text}"))\ndef {name}() -> None:\n    pass\n'
        for kind, text, name in steps
    )
    return head + body


def clean_tree(*, root: Path) -> None:
    """Create a made-up tree that follows every rule."""
    write(
        root=root,
        relative="tests/support/fake.py",
        text=fixture_module(names=("alpha",)),
    )
    write(
        root=root,
        relative="tests/support/steps/world.py",
        text=step_module(steps=(("given", "a thing", "a_thing"),)),
    )
    write(
        root=root,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import *  # noqa: F403\n"
            "from tests.support.steps.world import *  # noqa: F403\n"
        ),
    )


@pytest.mark.infrastructure
def test_problems_made_up_tree_that_follows_the_rules_has_none(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A tree with modules, steps and registrations that follow the rules is clean."""
    # Arrange
    clean_tree(root=tmp_path)

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_fixture_module_without_all_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A fixture module needs ``__all__`` so that a star import registers it."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/other.py",
        text=FIXTURE.format(name="beta"),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == ["tests/support/other.py: no __all__"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("listed", "message"),
    [
        pytest.param(
            ("alpha", "helper"),
            (
                "tests/support/fake.py: __all__ names helper, "
                "which is not a fixture defined here"
            ),
            id="not-a-fixture",
        ),
        pytest.param(
            (),
            "tests/support/fake.py: fixture alpha is not listed in __all__",
            id="not-listed",
        ),
    ],
)
def test_problems_all_that_differs_from_the_fixtures_is_reported(
    support_scanner: ModuleType, tmp_path: Path, listed: tuple[str, ...], message: str
) -> None:
    """``__all__`` names exactly the fixtures the module defines."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/fake.py",
        text=fixture_module(names=("alpha",), listed=listed),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [message]


@pytest.mark.infrastructure
def test_problems_step_module_with_all_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """An export list would hide the steps from pytest-bdd."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/steps/world.py",
        text=step_module(steps=(("given", "a thing", "a_thing"),), all_names=True),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        "tests/support/steps/world.py: a step module must not define __all__"
    ]


@pytest.mark.infrastructure
def test_problems_step_module_importing_a_conftest_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A step module never imports from a conftest."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/steps/world.py",
        text="from conftest import thing\n\n"
        + step_module(steps=(("given", "a thing", "a_thing"),)),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == ["tests/support/steps/world.py: imports from a conftest (conftest)"]


@pytest.mark.infrastructure
def test_problems_fixture_defined_in_a_support_module_and_a_conftest_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A fixture lives in one place only."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/aoc_framework/site/conftest.py",
        text=FIXTURE.format(name="alpha"),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        (
            "fixture alpha is defined more than once: "
            "tests/aoc_framework/site/conftest.py, tests/support/fake.py"
        )
    ]


@pytest.mark.infrastructure
def test_problems_fixture_defined_in_two_support_modules_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """Two support modules do not define the same fixture."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/more.py",
        text=fixture_module(names=("alpha",)),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        (
            "fixture alpha is defined more than once: "
            "tests/support/fake.py, tests/support/more.py"
        )
    ]


@pytest.mark.infrastructure
def test_problems_step_text_defined_twice_for_one_conftest_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """Two step modules that one conftest registers must not share a step text."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/steps/more.py",
        text=step_module(steps=(("given", "a thing", "a_thing_again"),)),
    )
    write(
        root=tmp_path,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import *  # noqa: F403\n"
            "from tests.support.steps.more import *  # noqa: F403\n"
            "from tests.support.steps.world import *  # noqa: F403\n"
        ),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        (
            "tests/aoc_framework/conftest.py: step given 'a thing' is defined by both "
            "tests/support/steps/more.py and tests/support/steps/world.py"
        )
    ]


@pytest.mark.infrastructure
def test_problems_same_step_text_with_another_kind_or_conftest_is_allowed(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """The same text as a given and as a when, or in another conftest, is fine."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/steps/more.py",
        text=step_module(steps=(("when", "a thing", "a_thing_when"),)),
    )
    write(
        root=tmp_path,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import *  # noqa: F403\n"
            "from tests.support.steps.more import *  # noqa: F403\n"
            "from tests.support.steps.world import *  # noqa: F403\n"
        ),
    )
    write(
        root=tmp_path,
        relative="tests/aoc_framework/site/conftest.py",
        text="from tests.support.steps.more import *  # noqa: F403\n",
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_star_import_without_noqa_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A star import without ``# noqa: F403`` would be flagged by Ruff."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import *\n"
            "from tests.support.steps.world import *  # noqa: F403\n"
        ),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        (
            "tests/aoc_framework/conftest.py:1: a star import of tests.support needs "
            "# noqa: F403"
        )
    ]


@pytest.mark.infrastructure
def test_problems_named_import_missing_from_the_conftest_all_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A fixture imported by name must be in ``__all__``, or Ruff removes the import."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import alpha\n"
            "from tests.support.steps.world import *  # noqa: F403\n"
        ),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == [
        (
            "tests/aoc_framework/conftest.py: imports alpha from tests.support "
            "but does not list it in __all__"
        )
    ]


@pytest.mark.infrastructure
def test_problems_named_import_listed_in_all_is_accepted(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """A fixture imported by name and listed in ``__all__`` is registered."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/aoc_framework/conftest.py",
        text=(
            "from tests.support.fake import alpha\n"
            "from tests.support.steps.world import *  # noqa: F403\n\n"
            '__all__ = ["alpha"]\n'
        ),
    )

    # Act
    found = support_scanner.problems(root=tmp_path, autouse=())

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_autouse_fixture_that_is_lost_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """Each autouse isolation fixture is defined in support and registered once."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/isolation.py",
        text=(
            'import pytest\n\n__all__ = ["kept", "unregistered"]\n\n\n'
            + AUTOUSE.replace("import pytest\n\n\n", "").format(name="kept")
            + "\n\n"
            + AUTOUSE.replace("import pytest\n\n\n", "").format(name="unregistered")
        ),
    )
    write(
        root=tmp_path,
        relative="tests/aoc_framework/site/conftest.py",
        text='from tests.support.isolation import kept\n\n__all__ = ["kept"]\n',
    )

    # Act
    found = support_scanner.problems(
        root=tmp_path, autouse=("kept", "unregistered", "missing")
    )

    # Assert
    assert found == [
        "autouse fixture missing is not defined in tests/support",
        "autouse fixture unregistered is not registered by any conftest",
    ]


@pytest.mark.infrastructure
def test_problems_real_repository_follows_the_support_rules(
    support_scanner: ModuleType,
) -> None:
    """The real ``tests/support`` and the conftests follow every rule."""
    # Act
    found = support_scanner.problems(root=REPOSITORY)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_bdd_autouse_problems_missing_conftest_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """Without ``tests/bdd/conftest.py`` nothing registers the isolation fixtures."""
    # Act
    found = support_scanner.bdd_autouse_problems(root=tmp_path, autouse=("kept",))

    # Assert
    assert found == ["tests/bdd/conftest.py is missing"]


@pytest.mark.infrastructure
def test_bdd_autouse_problems_unregistered_fixture_is_reported(
    support_scanner: ModuleType, tmp_path: Path
) -> None:
    """Each autouse fixture the BDD conftest does not register is named."""
    # Arrange
    clean_tree(root=tmp_path)
    write(
        root=tmp_path,
        relative="tests/support/isolation.py",
        text=(
            'import pytest\n\n__all__ = ["kept", "dropped"]\n\n\n'
            + AUTOUSE.replace("import pytest\n\n\n", "").format(name="kept")
            + "\n\n"
            + AUTOUSE.replace("import pytest\n\n\n", "").format(name="dropped")
        ),
    )
    write(
        root=tmp_path,
        relative="tests/bdd/conftest.py",
        text='from tests.support.isolation import kept\n\n__all__ = ["kept"]\n',
    )

    # Act
    found = support_scanner.bdd_autouse_problems(
        root=tmp_path, autouse=("kept", "dropped")
    )

    # Assert
    assert found == [
        "autouse fixture dropped is not registered by tests/bdd/conftest.py"
    ]


@pytest.mark.infrastructure
def test_bdd_autouse_problems_real_repository_registers_the_old_scope(
    support_scanner: ModuleType,
) -> None:
    """The real BDD conftest registers all four autouse isolation fixtures."""
    # Act
    found = support_scanner.bdd_autouse_problems(
        root=REPOSITORY, autouse=support_scanner.AUTOUSE
    )

    # Assert
    assert found == []
