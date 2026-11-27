"""The identification sent with every request to the site (FR-001, FR-002).

The text is ``<project name>/<project version> (<contact email>)``, or just
``<project name>/<project version>`` when the contact is empty. Name and version are
read from the project file (the project is not installed, so there is no package
metadata); the contact is a program-level setting whose rule is decided here, in one
place, so it can never put anything unsafe into a header.
"""

import re
import tomllib
from functools import cache
from pathlib import Path

from aoc_framework.site.errors import InvalidSettingError, ProjectIdentityError
from aoc_framework.users.paths import find_project_root

DEFAULT_CONTACT_EMAIL = "drotthoff@gmail.com"
PROJECT_FILE = "pyproject.toml"
SAFE_TOKEN = re.compile(r"[A-Za-z0-9._+-]+")
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
CONTACT_PATTERN = re.compile(rf"[A-Za-z0-9._%+-]+@{_LABEL}(?:\.{_LABEL})+")


def is_valid_contact(*, address: str) -> bool:
    """Tell whether ``address`` may be used as the contact in the identification.

    Args:
        address: The candidate contact.

    Returns:
        ``True`` for an empty text (no contact) or a simple ``local@domain`` address
        with no space, parenthesis, quote, comma, or control character. This is not
        a full email grammar: it keeps the header safe and catches typos.
    """
    return address == "" or CONTACT_PATTERN.fullmatch(address) is not None


@cache
def _read_identity(*, folder: Path) -> tuple[str, str]:
    """Read the name and version from ``folder/pyproject.toml``."""
    path = folder / PROJECT_FILE
    try:
        project = tomllib.loads(path.read_text(encoding="utf-8")).get("project")
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ProjectIdentityError(
            path=str(path), reason=type(error).__name__
        ) from error
    values = []
    for field in ("name", "version"):
        value = project.get(field) if isinstance(project, dict) else None
        if not isinstance(value, str) or SAFE_TOKEN.fullmatch(value) is None:
            reason = f"the project {field} is missing or has characters not allowed"
            raise ProjectIdentityError(path=str(path), reason=reason)
        values.append(value)
    return values[0], values[1]


def project_identity(*, root: Path | None = None) -> tuple[str, str]:
    """Return the project's name and version.

    Args:
        root: The folder holding ``pyproject.toml``; the project root when omitted.

    Returns:
        The name and the version.

    Raises:
        ProjectIdentityError: If the file, the name, or the version is unusable.
    """
    folder = root if root is not None else find_project_root(start=Path(__file__))
    return _read_identity(folder=folder)


def user_agent(*, contact_email: str, root: Path | None = None) -> str:
    """Build the identification sent with every request.

    Args:
        contact_email: The contact address, or an empty text for none.
        root: The folder holding ``pyproject.toml``; the project root when omitted.

    Returns:
        ``<name>/<version> (<contact_email>)``, or ``<name>/<version>`` without a
        contact.

    Raises:
        InvalidSettingError: If the contact is not acceptable.
        ProjectIdentityError: If the project name or version cannot be read.
    """
    if not is_valid_contact(address=contact_email):
        raise InvalidSettingError(setting="contact_email", value=contact_email)
    name, version = project_identity(root=root)
    text = f"{name}/{version}"
    return f"{text} ({contact_email})" if contact_email else text
