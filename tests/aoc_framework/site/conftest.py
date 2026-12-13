"""Register the shared fixtures and steps of the site scenarios.

Nothing is defined here.

``site_state`` keeps the site gate and aocd's HTTP client independent from one test to
the next; the people, the fake site steps and the request steps are shared with the
cache scenarios and live in ``tests/support``.
"""

from tests.support.bdd_world import *  # noqa: F403
from tests.support.isolation import site_state
from tests.support.steps.fake_site import *  # noqa: F403
from tests.support.steps.site import *  # noqa: F403

__all__ = ["site_state"]
