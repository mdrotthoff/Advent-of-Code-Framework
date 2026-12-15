"""Check the project's package registry before a version is published.

Run by the manual CI job ``publish`` (and ``registry_probe``), never on its own::

    python -m tools.registry_check [--probe] [--require-tip] [--api-url URL]
        [--project-id ID] [--token-env NAME] [--pyproject FILE]

Without options it asks the project's package list whether this package's name and exact
version are already there (exit 0 if not, 1 if they are or if the answer cannot be
trusted: the check fails closed). ``--require-tip`` also demands that ``CI_COMMIT_SHA``
is the tip of the default branch, so an old pipeline cannot publish an old commit.
``--probe`` only lists the registry, to show that the credential may do so.

The credential is the job token (header ``JOB-TOKEN``) or, if the variable
``REGISTRY_CHECK_TOKEN`` is set, that token (header ``PRIVATE-TOKEN``). Neither, no
header and not the repository address (which carries a token in CI) is ever printed; an
error is reported by its status code or class name only. The script writes no file and
uses the standard library only. The contract is
``specs/007-publication/contracts/publish-job.md``.

Exit status: 0 allowed, 1 refused or not checkable (one line names the reason),
2 a bad argument.
"""

# Standard libraries
import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
# None

# Local application
# None

TIMEOUT = 20.0
MAX_PAGES = 20
PER_PAGE = "100"
ALTERNATIVE_TOKEN = "REGISTRY_CHECK_TOKEN"  # noqa: S105  # a variable name, not a secret


class CheckError(Exception):
    """The registry cannot be checked; the text is the reason (never a secret)."""


@dataclass(frozen=True)
class Settings:
    """Where to ask, with which credential, and what the tip check compares."""

    api_url: str
    project_id: str
    header: str
    token: str
    repository_url: str = ""
    commit: str = ""
    branch: str = ""


def normalise(*, name: str) -> str:
    """Return ``name`` in its PEP 503 normalised form."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_package(*, pyproject: Path) -> tuple[str, str]:
    """Return the name and version of the package in the project file.

    Raises:
        CheckError: If the file cannot be read or lacks a name or a version.
    """
    try:
        project = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
        name, version = project["name"], project["version"]
    except (OSError, ValueError, KeyError) as error:
        message = "cannot read the project file"
        raise CheckError(message) from error
    if not isinstance(name, str) or not isinstance(version, str):
        message = "cannot read the project file"
        raise CheckError(message)
    return name, version


def is_listed(*, entries: Sequence[object], name: str, version: str) -> bool:
    """Return whether an entry has this package's normalised name and exact version.

    The API's own filter may match loosely, so every entry is compared here; the
    entry's ``status`` is not looked at.

    Raises:
        CheckError: If an entry has no string ``name`` or ``version``.
    """
    wanted = normalise(name=name)
    found = False
    for entry in entries:
        if not (
            isinstance(entry, dict)
            and isinstance(entry.get("name"), str)
            and isinstance(entry.get("version"), str)
        ):
            message = "entry without a name or version"
            raise CheckError(message)
        if normalise(name=entry["name"]) == wanted and entry["version"] == version:
            found = True
    return found


def required(*, environment: Mapping[str, str], name: str) -> str:
    """Return the value of a required variable, or raise naming only its name.

    Raises:
        CheckError: If the variable is missing or empty (the message names only the
            variable).
    """
    value = environment.get(name, "")
    if not value:
        message = f"missing {name}"
        raise CheckError(message)
    return value


def build_settings(
    *, arguments: argparse.Namespace, environment: Mapping[str, str]
) -> Settings:
    """Combine the options and the environment into the settings of one run.

    Raises:
        CheckError: If a needed value is missing (the error names the variable).
    """
    api_url = arguments.api_url or required(
        environment=environment, name="CI_API_V4_URL"
    )
    project_id = arguments.project_id or required(
        environment=environment, name="CI_PROJECT_ID"
    )
    alternative = environment.get(ALTERNATIVE_TOKEN, "")
    if alternative:
        header, token = "PRIVATE-TOKEN", alternative
    else:
        header = "JOB-TOKEN"
        token = required(environment=environment, name=arguments.token_env)
    tip: dict[str, str] = {}
    if arguments.require_tip:
        tip = {
            "repository_url": required(
                environment=environment, name="CI_REPOSITORY_URL"
            ),
            "commit": required(environment=environment, name="CI_COMMIT_SHA"),
            "branch": required(environment=environment, name="CI_DEFAULT_BRANCH"),
        }
    return Settings(
        api_url=api_url.rstrip("/"),
        project_id=project_id,
        header=header,
        token=token,
        **tip,
    )


def open_page(
    *, settings: Settings, query: Mapping[str, str]
) -> urllib.request.addinfourl:
    """Return the response of one GET of the package list (a 2xx answer only)."""
    opener = urllib.request.OpenerDirector()
    # No redirect handler on purpose: a 3xx must not be followed, so the credential is
    # never sent to another address.
    for handler in (
        urllib.request.HTTPHandler(),
        urllib.request.HTTPSHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    project = urllib.parse.quote(settings.project_id, safe="")
    address = (
        f"{settings.api_url}/projects/{project}/packages?"
        + urllib.parse.urlencode(query)
    )
    request = urllib.request.Request(  # noqa: S310  # the address is the project's API
        address, headers={settings.header: settings.token}, method="GET"
    )
    return opener.open(request, timeout=TIMEOUT)


def fetch_packages(*, settings: Settings, filters: Mapping[str, str]) -> list[object]:
    """Return every listed entry, following ``X-Next-Page`` up to ``MAX_PAGES``.

    Raises:
        CheckError: On any status but 200 (``HTTP <code>``), a network error (the class
            name), a body that is not a JSON list, or too many pages.
    """
    entries: list[object] = []
    page = ""
    for _ in range(MAX_PAGES):
        query = {**filters, "per_page": PER_PAGE, **({"page": page} if page else {})}
        try:
            with open_page(settings=settings, query=query) as response:
                body = response.read()
                page = (response.headers.get("X-Next-Page") or "").strip()
        except urllib.error.HTTPError as error:
            message = f"HTTP {error.code}"
            raise CheckError(message) from None
        except (OSError, ValueError) as error:
            raise CheckError(type(error).__name__) from None
        try:
            batch = json.loads(body)
        except ValueError:
            message = "not JSON"
            raise CheckError(message) from None
        if not isinstance(batch, list):
            message = "unexpected answer"
            raise CheckError(message)
        entries.extend(batch)
        if not page:
            return entries
    message = "too many pages"
    raise CheckError(message)


def is_tip(*, settings: Settings) -> bool:
    """Return whether the commit is the tip of the default branch of the remote.

    The remote's address (it carries a token in CI) is passed to ``git`` only; the
    child's standard error is discarded and empty or failed output counts as unreadable.
    """
    environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        done = subprocess.run(  # noqa: S603  # fixed command, no shell
            [  # noqa: S607  # git is found on PATH, as everywhere
                "git",
                "ls-remote",
                settings.repository_url,
                f"refs/heads/{settings.branch}",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=environment,
            timeout=TIMEOUT,
            check=False,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    fields = done.stdout.split()
    return done.returncode == 0 and bool(fields) and fields[0] == settings.commit


def parse_arguments(*, argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line (exit status 2 on a bad argument)."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.registry_check",
        description="Check the package registry before publishing.",
    )
    parser.add_argument("--probe", action="store_true", help="only list the registry")
    parser.add_argument(
        "--require-tip", action="store_true", help="the commit must be the branch tip"
    )
    parser.add_argument("--api-url", default=None, help="default: CI_API_V4_URL")
    parser.add_argument("--project-id", default=None, help="default: CI_PROJECT_ID")
    parser.add_argument(
        "--token-env", default="CI_JOB_TOKEN", help="variable that holds the token"
    )
    parser.add_argument(
        "--pyproject", type=Path, default=Path("pyproject.toml"), help="project file"
    )
    return parser.parse_args(argv)


def probe(*, settings: Settings) -> int:
    """List the registry only; report whether the credential may do so."""
    try:
        entries = fetch_packages(settings=settings, filters={"package_type": "pypi"})
    except CheckError as error:
        sys.stderr.write(f"registry_check: list not allowed or unusable ({error})\n")
        return 1
    sys.stdout.write(f"registry_check: list allowed ({len(entries)} packages)\n")
    return 0


def verify(*, settings: Settings, pyproject: Path) -> int:
    """Refuse a version that the registry already lists; allow any other."""
    raw_name, version = read_package(pyproject=pyproject)
    name = normalise(name=raw_name)
    filters = {
        "package_type": "pypi",
        "package_name": name,
        "package_version": version,
    }
    entries = fetch_packages(settings=settings, filters=filters)
    if is_listed(entries=entries, name=name, version=version):
        sys.stderr.write(
            f"registry_check: {name} {version} is already in the registry; "
            "nothing was uploaded\n"
        )
        return 1
    sys.stdout.write(f"registry_check: {name} {version} is not in the registry\n")
    return 0


def run(*, arguments: argparse.Namespace, environment: Mapping[str, str]) -> int:
    """Run the requested check and return the exit status."""
    settings = build_settings(arguments=arguments, environment=environment)
    if arguments.require_tip and not is_tip(settings=settings):
        sys.stderr.write(
            f"registry_check: this commit is not the tip of {settings.branch}; "
            "nothing was uploaded\n"
        )
        return 1
    if arguments.probe:
        return probe(settings=settings)
    return verify(settings=settings, pyproject=arguments.pyproject)


def main(
    *,
    argv: Sequence[str] | None = None,
    environment: Mapping[str, str] | None = None,
) -> int:
    """Run the check; return the exit status (0, 1 or 2)."""
    try:
        arguments = parse_arguments(argv=argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2
    try:
        return run(
            arguments=arguments,
            environment=os.environ if environment is None else environment,
        )
    except CheckError as error:
        sys.stderr.write(
            f"registry_check: cannot check the registry ({error}); "
            "nothing was uploaded\n"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main(argv=None))
