"""Unit tests for the lazy exports of ``aoc_framework.site`` (in this process)."""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from aoc_framework import site
from aoc_framework.site import errors, settings


@pytest.mark.unit
def test_an_exported_name_is_the_object_of_its_module_and_is_then_kept() -> None:
    """Show that an exported name is the object of its module and is then kept."""
    # Act
    value = site.SubmissionRejectedError

    # Assert
    assert value is errors.SubmissionRejectedError
    assert "SubmissionRejectedError" in vars(site)  # kept after the first access


@pytest.mark.unit
def test_every_error_name_resolves_to_a_site_error_class() -> None:
    """Show that every error name resolves to a site error class."""
    # Act
    error_names = [n for n in site.__all__ if site._EXPORTS[n] == errors.__name__]

    # Assert
    assert len(error_names) == 8
    for name in error_names:
        assert issubclass(getattr(site, name), errors.SiteError), name


@pytest.mark.unit
def test_the_settings_names_are_the_objects_of_the_settings_module() -> None:
    """Show that the settings names are the objects of the settings module."""
    # Act / Assert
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
    """Show that the repair names are the objects of the repair module."""
    # Arrange
    from aoc_framework.site import repair  # noqa: PLC0415  # imported when the test runs

    # Act / Assert
    for name in ("RepairAction", "RepairReport", "repair_settings"):
        assert getattr(site, name) is getattr(repair, name), name


@pytest.mark.unit
def test_all_matches_the_export_table_and_dir_lists_it() -> None:
    """Show that all matches the export table and dir lists it."""
    # Act / Assert
    assert set(site.__all__) == set(site._EXPORTS)
    assert set(site.__all__) <= set(dir(site))
    assert dir(site) == sorted(dir(site))
    assert "importlib" in dir(site)  # the module's own attributes are listed too
    assert len(dir(site)) == len(set(dir(site)))


@pytest.mark.unit
def test_an_unknown_name_raises_attribute_error() -> None:
    """Show that an unknown name raises attribute error."""
    # Act / Assert
    with pytest.raises(AttributeError) as caught:
        site.no_such_name

    assert str(caught.value) == (
        "module 'aoc_framework.site' has no attribute 'no_such_name'"
    )


@pytest.mark.unit
def test_the_unlock_names_are_the_objects_of_the_unlock_module() -> None:
    """Show that the unlock names are the objects of the unlock module."""
    # Arrange
    from aoc_framework.site import unlock  # noqa: PLC0415  # imported when the test runs

    # Act / Assert
    for name in (
        "opening_moment",
        "time_until_unlock",
        "is_unlocked",
        "require_unlocked",
    ):
        assert getattr(site, name) is getattr(unlock, name), name


@pytest.mark.unit
def test_the_submission_names_are_the_objects_of_the_submission_module() -> None:
    """Show that the submission names are the objects of the submission module."""
    # Arrange
    from aoc_framework.site import submission  # noqa: PLC0415  # imported when the test runs

    # Act / Assert
    assert site.SubmitKind is submission.SubmitKind
    assert site.SubmitResult is submission.SubmitResult
