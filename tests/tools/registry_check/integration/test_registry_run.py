"""Integration tests: the registry check against loopback servers.

Each answer of the decision table is served by a loopback ``pytest-httpserver``; the
token is made up and built at run time, and every output is scanned for it.
"""

# Standard libraries
import socket
import time
from collections.abc import Callable
from pathlib import Path

# Third-party packages
import pytest
from pytest_httpserver import HTTPServer

# Local application
from tools import registry_check as check

NAME = "advent-of-code-framework"
PACKAGES = "/api/v4/projects/7/packages"
FILTERS = {
    "package_type": "pypi",
    "package_name": NAME,
    "package_version": "0.3.0",
    "per_page": "100",
}


def run(
    capsys: pytest.CaptureFixture[str],
    environment: dict[str, str],
    pyproject: Path,
    *extra: str,
) -> tuple[int, str, str]:
    """Run the tool and return the exit status, standard output and standard error."""
    capsys.readouterr()
    status = check.main(
        argv=["--pyproject", str(pyproject), *extra], environment=environment
    )
    captured = capsys.readouterr()
    return status, captured.out, captured.err


def api(server: HTTPServer) -> str:
    """Return the API base of a loopback server."""
    return server.url_for("/api/v4")


@pytest.mark.integration
def test_a_version_that_is_not_listed_may_be_published(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    token: str,
) -> None:
    """Show that a version that is not listed may be published."""
    # Arrange
    httpserver.expect_request(PACKAGES, query_string=FILTERS).respond_with_json([])

    # Act
    status, out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert (status, err) == (0, "")
    assert out == f"registry_check: {NAME} 0.3.0 is not in the registry\n"
    request = httpserver.log[0][0]
    assert request.method == "GET"
    assert request.headers.get("JOB-TOKEN") == token
    assert request.headers.get("PRIVATE-TOKEN") is None
    assert token not in out + err


@pytest.mark.integration
def test_a_listed_version_stops_the_job_whatever_its_status(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a listed version stops the job whatever its status."""
    # Arrange
    listed = [
        {"name": "other", "version": "0.3.0"},
        {"name": NAME, "version": "0.2.0"},
        {"name": NAME, "version": "0.3.0", "status": "pending_destruction"},
    ]
    httpserver.expect_request(PACKAGES).respond_with_json(listed)

    # Act
    status, out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert status == 1
    assert out == ""
    assert err == (
        f"registry_check: {NAME} 0.3.0 is already in the registry; "
        "nothing was uploaded\n"
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "listed",
    [
        [{"name": NAME, "version": "0.2.0"}],
        [{"name": NAME + "-extra", "version": "0.3.0"}],
        [{"name": "other", "version": "0.3.0"}],
    ],
)
def test_another_version_or_another_package_does_not_block(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    listed: list[dict[str, str]],
) -> None:
    """Show that another version or another package does not block."""
    # Arrange
    httpserver.expect_request(PACKAGES).respond_with_json(listed)

    # Act
    status, _out, _err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert status == 0


@pytest.mark.integration
@pytest.mark.parametrize("code", [401, 403, 404, 500])
def test_any_other_status_cannot_be_checked(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    code: int,
) -> None:
    """Show that any other status cannot be checked."""
    # Arrange
    httpserver.expect_request(PACKAGES).respond_with_data("denied", status=code)

    # Act
    status, out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert (status, out) == (1, "")
    assert err == (
        f"registry_check: cannot check the registry (HTTP {code}); "
        "nothing was uploaded\n"
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "case",
    [
        ("<html>not json</html>", "not JSON"),
        ('{"name": "x"}', "unexpected answer"),
        ('[{"name": "x"}]', "entry without a name or version"),
    ],
)
def test_an_unusable_body_cannot_be_checked(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    case: tuple[str, str],
) -> None:
    """Show that an unusable body cannot be checked."""
    # Arrange
    body, reason = case
    httpserver.expect_request(PACKAGES).respond_with_data(body)

    # Act
    status, _out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert status == 1
    assert f"cannot check the registry ({reason})" in err


@pytest.mark.integration
def test_the_next_page_is_followed_with_100_per_page(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the next page is followed with 100 per page."""
    # Arrange
    httpserver.expect_request(PACKAGES, query_string=FILTERS).respond_with_json(
        [{"name": "other", "version": "1"}], headers={"X-Next-Page": "2"}
    )
    httpserver.expect_request(
        PACKAGES, query_string={**FILTERS, "page": "2"}
    ).respond_with_json([{"name": NAME, "version": "0.3.0"}])

    # Act
    status, _out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert status == 1
    assert "already in the registry" in err
    assert len(httpserver.log) == 2


@pytest.mark.integration
def test_too_many_pages_cannot_be_checked(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that too many pages cannot be checked."""
    # Arrange
    httpserver.expect_request(PACKAGES).respond_with_json(
        [], headers={"X-Next-Page": "2"}
    )

    # Act
    status, _out, err = run(capsys, make_environment(api(httpserver)), pyproject)

    # Assert
    assert status == 1
    assert "too many pages" in err
    assert len(httpserver.log) == check.MAX_PAGES


@pytest.mark.integration
def test_a_redirect_is_not_followed_and_the_token_goes_nowhere_else(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a redirect is not followed and the token goes nowhere else."""
    # Act / Assert
    with HTTPServer(host="127.0.0.1", port=0) as elsewhere:
        elsewhere.expect_request("/stolen").respond_with_json([])
        httpserver.expect_request(PACKAGES).respond_with_data(
            "", status=302, headers={"Location": elsewhere.url_for("/stolen")}
        )

        status, _out, err = run(capsys, make_environment(api(httpserver)), pyproject)

        assert status == 1
        assert "HTTP 302" in err
        assert elsewhere.log == []


@pytest.mark.integration
def test_a_refused_connection_is_reported_by_class_name_only(
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a refused connection is reported by class name only."""
    # Arrange
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    # Act
    status, _out, err = run(
        capsys, make_environment(f"http://127.0.0.1:{port}/api/v4"), pyproject
    )

    # Assert
    assert status == 1
    assert "cannot check the registry (URLError)" in err
    assert str(port) not in err


@pytest.mark.integration
def test_the_alternative_token_is_the_only_credential_sent(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    token: str,
) -> None:
    """Show that the alternative token is the only credential sent."""
    # Arrange
    alternative = token + "-alt"
    httpserver.expect_request(PACKAGES).respond_with_json([])
    environment = make_environment(api(httpserver), REGISTRY_CHECK_TOKEN=alternative)

    # Act
    status, out, err = run(capsys, environment, pyproject)

    # Assert
    request = httpserver.log[0][0]
    assert status == 0
    assert request.headers.get("PRIVATE-TOKEN") == alternative
    assert request.headers.get("JOB-TOKEN") is None
    assert token not in request.headers.values()
    assert alternative not in out + err


@pytest.mark.integration
def test_the_probe_reports_how_many_packages_it_could_list(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the probe reports how many packages it could list."""
    # Arrange
    httpserver.expect_request(PACKAGES).respond_with_json(
        [{"name": "a", "version": "1"}, {"name": "b"}]
    )

    # Act
    status, out, err = run(
        capsys, make_environment(api(httpserver)), pyproject, "--probe"
    )

    # Assert
    request = httpserver.log[0][0]
    assert (status, err) == (0, "")
    assert out == "registry_check: list allowed (2 packages)\n"
    assert request.method == "GET"
    assert request.args.get("package_name") is None
    assert len(httpserver.log) == 1


@pytest.mark.integration
@pytest.mark.parametrize(
    "case",
    [
        ("denied", 401, "HTTP 401"),
        ("denied", 403, "HTTP 403"),
        ("not json", 200, "not JSON"),
    ],
)
def test_the_probe_names_why_the_list_is_not_usable(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    case: tuple[str, int, str],
) -> None:
    """Show that the probe names why the list is not usable."""
    # Arrange
    body, code, reason = case
    httpserver.expect_request(PACKAGES).respond_with_data(body, status=code)

    # Act
    status, out, err = run(
        capsys, make_environment(api(httpserver)), pyproject, "--probe"
    )

    # Assert
    assert (status, out) == (1, "")
    assert err == f"registry_check: list not allowed or unusable ({reason})\n"


@pytest.mark.integration
def test_the_tip_is_checked_before_the_registry_is_asked(
    httpserver: HTTPServer,
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    remote_repo: tuple[Path, str],
) -> None:
    """Show that the tip is checked before the registry is asked."""
    # Arrange
    path, tip = remote_repo
    httpserver.expect_request(PACKAGES).respond_with_json([])
    environment = make_environment(
        api(httpserver),
        CI_REPOSITORY_URL=str(path),
        CI_COMMIT_SHA="c" * 40,
        CI_DEFAULT_BRANCH="main",
    )

    old, _o, old_err = run(capsys, environment, pyproject, "--require-tip")
    environment["CI_COMMIT_SHA"] = tip

    # Act
    new, new_out, _e = run(capsys, environment, pyproject, "--require-tip")

    # Assert
    assert old == 1
    assert old_err == (
        "registry_check: this commit is not the tip of main; nothing was uploaded\n"
    )
    assert len(httpserver.log) == 1  # only the second run asked the registry
    assert new == 0
    assert "is not in the registry" in new_out
    assert str(path) not in old_err + new_out


@pytest.mark.integration
def test_a_server_that_never_answers_is_given_up_on(
    make_environment: Callable[..., dict[str, str]],
    pyproject: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a server that never answers is given up on."""
    # Arrange
    monkeypatch.setattr(check, "TIMEOUT", 0.5)

    # Act
    with socket.socket() as silent:
        silent.bind(("127.0.0.1", 0))
        silent.listen()
        port = silent.getsockname()[1]
        started = time.monotonic()

        status, _out, err = run(
            capsys, make_environment(f"http://127.0.0.1:{port}/api/v4"), pyproject
        )

    # Assert
    assert status == 1
    assert "cannot check the registry (" in err
    assert time.monotonic() - started < 10
