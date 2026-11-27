"""Unit tests for the identity constants carried by the package (FR-012, FR-014)."""

import re

import pytest

import aoc_framework
from aoc_framework import _about


@pytest.mark.unit
def test_the_package_carries_the_distribution_name() -> None:
    assert _about.NAME == "advent-of-code-framework"


@pytest.mark.unit
def test_the_version_has_the_strict_three_part_form() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", _about.VERSION)


@pytest.mark.unit
def test_the_package_exposes_the_version() -> None:
    assert aoc_framework.__version__ == _about.VERSION
