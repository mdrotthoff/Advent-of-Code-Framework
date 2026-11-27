"""BDD: missing and expired tokens are reported clearly (US3-1, US3-2, FR-010)."""

import pytest
from pytest_bdd import scenarios

pytestmark = pytest.mark.bdd

scenarios("features/error_messages.feature")
