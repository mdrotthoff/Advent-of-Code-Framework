"""Register the plain-browser fakes and the isolation of the places a test may touch."""

from tests.support.isolation import isolated_places
from tests.support.plain_browser import *  # noqa: F403

__all__ = ["isolated_places"]
