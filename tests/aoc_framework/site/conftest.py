"""Register the isolation of the site tests; nothing is defined here.

``site_state`` keeps the site gate and aocd's HTTP client independent from one test to
the next. It is defined in ``tests/support``.
"""

from tests.support.isolation import site_state

__all__ = ["site_state"]
