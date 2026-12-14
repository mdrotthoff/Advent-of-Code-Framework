"""The identification sent with every request to the site (FR-001, FR-002).

The text is ``<package name>/<package version> (<contact email>)``, or just
``<package name>/<package version>`` when the contact is empty. Name and version are
carried by the package itself (``aoc_framework._about``), so the text is the same in a
checkout, in a source copy and when installed; no file is read. The contact is a
program-level setting whose rule is decided here, in one place, so it can never put
anything unsafe into a header.
"""

# Standard libraries
import re

# Third-party packages
# None
# Local application
from aoc_framework import _about
from aoc_framework.site.errors import InvalidSettingError, ProjectIdentityError

DEFAULT_CONTACT_EMAIL = "drotthoff@gmail.com"
SAFE_TOKEN = re.compile(r"[A-Za-z0-9._+-]+")
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
CONTACT_PATTERN = re.compile(rf"[A-Za-z0-9._%+-]+@{_LABEL}(?:\.{_LABEL})+")


def is_valid_contact(address: str) -> bool:
    """Tell whether ``address`` may be used as the contact in the identification.

    Args:
        address: The candidate contact.

    Returns:
        ``True`` for an empty text (no contact) or a simple ``local@domain`` address
        with no space, parenthesis, quote, comma, or control character. This is not
        a full email grammar: it keeps the header safe and catches typos.
    """
    return address == "" or CONTACT_PATTERN.fullmatch(address) is not None


def project_identity() -> tuple[str, str]:
    """Return the package's name and version.

    Both are read from ``aoc_framework._about`` at call time (nothing is cached, so a
    patched value takes effect at once) and checked for characters that are safe in a
    request header.

    Returns:
        The name and the version.

    Raises:
        ProjectIdentityError: If the name or the version is unusable.
    """
    values = []
    for field, value in (("name", _about.NAME), ("version", _about.VERSION)):
        if not isinstance(value, str) or SAFE_TOKEN.fullmatch(value) is None:
            reason = (
                f"the package {field} is empty or has characters that are not allowed"
            )
            raise ProjectIdentityError(source=_about.__name__, reason=reason)
        values.append(value)
    return values[0], values[1]


def user_agent(contact_email: str) -> str:
    """Build the identification sent with every request.

    Args:
        contact_email: The contact address, or an empty text for none.

    Returns:
        ``<name>/<version> (<contact_email>)``, or ``<name>/<version>`` without a
        contact.

    Raises:
        InvalidSettingError: If the contact is not acceptable.
        ProjectIdentityError: If the package name or version cannot be used.
    """
    if not is_valid_contact(address=contact_email):
        raise InvalidSettingError(setting="contact_email", value=contact_email)
    name, version = project_identity()
    text = f"{name}/{version}"
    return f"{text} ({contact_email})" if contact_email else text
