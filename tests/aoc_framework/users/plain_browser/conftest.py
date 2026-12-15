"""Register the plain-browser fakes and the isolation of the places a test may touch."""

# Standard libraries
# None

# Third-party packages
# None

# Local application
from tests.support.isolation import isolated_places
from tests.support.plain_browser import *  # noqa: F403  # shared fixtures

__all__ = ["isolated_places"]
