"""Unit tests for the lazy exports of ``framework.site`` (in this process)."""

import pytest

from framework import site
from framework.site import errors


@pytest.mark.unit
def test_an_exported_name_is_the_object_of_its_module_and_is_then_kept() -> None:
    value = site.SubmissionRejectedError

    assert value is errors.SubmissionRejectedError
    assert "SubmissionRejectedError" in vars(site)  # kept after the first access


@pytest.mark.unit
def test_every_exported_name_resolves_to_a_site_error_class() -> None:
    for name in site.__all__:
        assert issubclass(getattr(site, name), errors.SiteError), name


@pytest.mark.unit
def test_all_matches_the_export_table_and_dir_lists_it() -> None:
    assert set(site.__all__) == set(site._EXPORTS)  # noqa: SLF001
    assert set(site.__all__) <= set(dir(site))
    assert dir(site) == sorted(dir(site))


@pytest.mark.unit
def test_an_unknown_name_raises_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no_such_name"):
        site.no_such_name  # noqa: B018
