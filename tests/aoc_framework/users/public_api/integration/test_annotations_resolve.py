"""Integration tests: the annotations of ``aoc_framework.users`` resolve at run time.

``inspect.signature`` and ``typing.get_type_hints`` work on every exported function,
constructor and public method, so ``help()``, an editor or a documentation tool never
meets an undefined name (FR-006, SC-003).
"""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

PACKAGE = "users"


@pytest.mark.integration
def test_every_public_annotation_resolves(surface: ModuleType) -> None:
    entries = surface.public_entries(package=PACKAGE)
    problems = [
        problem
        for entry in entries
        if (problem := surface.annotation_problem(entry=entry)) is not None
    ]

    assert len(entries) >= 1
    assert problems == []
