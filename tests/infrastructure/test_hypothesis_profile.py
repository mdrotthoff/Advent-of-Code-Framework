"""Unit tests: the project Hypothesis profile that tests/conftest.py loads.

A per-example deadline makes a property test fail whenever the machine is busy (the
whole suite runs in parallel under pytest-xdist): Hypothesis reports "Unreliable test
timings" for an example that is fast on replay. The project profile switches the
deadline off for every property test, once, in one place.
"""

import pytest
from hypothesis import settings

PROFILE_NAME = "project"


@pytest.mark.infrastructure
def test_the_project_profile_is_the_one_in_force() -> None:
    assert settings.get_current_profile_name() == PROFILE_NAME


@pytest.mark.infrastructure
def test_the_project_profile_has_no_per_example_deadline() -> None:
    default = settings.default

    assert default is not None
    assert default.deadline is None


@pytest.mark.infrastructure
def test_a_test_without_its_own_settings_gets_no_deadline() -> None:
    assert settings().deadline is None
