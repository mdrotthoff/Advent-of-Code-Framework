"""Unit tests for the lazy exports of ``aoc_framework.site`` (in this process)."""

import pytest

from aoc_framework import site
from aoc_framework.site import errors, settings


@pytest.mark.unit
def test_an_exported_name_is_the_object_of_its_module_and_is_then_kept() -> None:
    value = site.SubmissionRejectedError

    assert value is errors.SubmissionRejectedError
    assert "SubmissionRejectedError" in vars(site)  # kept after the first access


@pytest.mark.unit
def test_every_error_name_resolves_to_a_site_error_class() -> None:
    error_names = [n for n in site.__all__ if site._EXPORTS[n] == errors.__name__]  # noqa: SLF001

    assert len(error_names) == 8
    for name in error_names:
        assert issubclass(getattr(site, name), errors.SiteError), name


@pytest.mark.unit
def test_the_settings_names_are_the_objects_of_the_settings_module() -> None:
    for name in (
        "SiteSettings",
        "current_settings",
        "reload_settings",
        "wait_limit_for",
        "set_request_gap",
        "set_default_wait_limit",
        "set_contact_email",
        "set_wait_limit",
        "clear_wait_limit",
    ):
        assert getattr(site, name) is getattr(settings, name), name


@pytest.mark.unit
def test_the_repair_names_are_the_objects_of_the_repair_module() -> None:
    from aoc_framework.site import repair  # noqa: PLC0415

    for name in ("RepairAction", "RepairReport", "repair_settings"):
        assert getattr(site, name) is getattr(repair, name), name


@pytest.mark.unit
def test_all_matches_the_export_table_and_dir_lists_it() -> None:
    assert set(site.__all__) == set(site._EXPORTS)  # noqa: SLF001
    assert set(site.__all__) <= set(dir(site))
    assert dir(site) == sorted(dir(site))


@pytest.mark.unit
def test_an_unknown_name_raises_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no_such_name"):
        site.no_such_name  # noqa: B018


@pytest.mark.unit
def test_the_unlock_names_are_the_objects_of_the_unlock_module() -> None:
    from aoc_framework.site import unlock  # noqa: PLC0415

    for name in (
        "opening_moment",
        "time_until_unlock",
        "is_unlocked",
        "require_unlocked",
    ):
        assert getattr(site, name) is getattr(unlock, name), name


@pytest.mark.unit
def test_the_submission_names_are_the_objects_of_the_submission_module() -> None:
    from aoc_framework.site import submission  # noqa: PLC0415

    assert site.SubmitKind is submission.SubmitKind
    assert site.SubmitResult is submission.SubmitResult
