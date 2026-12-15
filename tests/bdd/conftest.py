"""Register the shared fixtures of the BDD scenarios; nothing is defined here.

Every fixture, double and autouse isolation fixture lives in ``tests/support``. The
four autouse fixtures (``aocd_state``, ``quiet_policy``, ``site_state`` and
``isolated_places``) keep each scenario independent of process-wide state, in every
specification folder. The shared steps are registered by the conftest of the folder
whose scenarios use them.
"""

# Standard libraries
# None

# Third-party packages
# None

# Local application
from tests.support.accounts import *  # noqa: F403  # shared fixtures
from tests.support.bdd_scene import *  # noqa: F403  # shared fixtures
from tests.support.bdd_world import *  # noqa: F403  # shared fixtures
from tests.support.clocks import *  # noqa: F403  # shared fixtures
from tests.support.data_folder import *  # noqa: F403  # shared fixtures
from tests.support.fake_owner import *  # noqa: F403  # shared fixtures
from tests.support.fake_site import *  # noqa: F403  # shared fixtures
from tests.support.isolation import (
    aocd_state,
    isolated_places,
    preserved_client_state,
    quiet_policy,
    site_state,
)
from tests.support.plain_browser import *  # noqa: F403  # shared fixtures
from tests.support.users_cli import *  # noqa: F403  # shared fixtures

__all__ = [
    "aocd_state",
    "isolated_places",
    "preserved_client_state",
    "quiet_policy",
    "site_state",
]
