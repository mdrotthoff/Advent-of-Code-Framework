"""BDD: missing and expired tokens are reported clearly (US3-1, US3-2, FR-010)."""

# Standard libraries
# None

# Third-party packages
import pytest
from pytest_bdd import scenarios

# Local application
# None

pytestmark = pytest.mark.bdd

scenarios("error_messages.feature")
