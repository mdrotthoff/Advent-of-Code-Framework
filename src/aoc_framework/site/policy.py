"""The request policy: every request is identified and spaced (FR-001 to FR-004).

:func:`install` puts the policy on aocd's one process-wide HTTP client. The gateway
(``aoc_framework.users._aocd``) calls it when it is imported, so the policy is in force
before the first request, whichever module is used first (FR-002).

aocd builds a request's headers (``pool_manager.headers | {"Cookie": ...}``) *before*
it calls its limiter, so a header changed inside the limiter would reach the request one
request late. The client's header mapping is therefore replaced by one that refreshes
the ``User-Agent`` whenever the headers are merged for a request, and the limiter
refreshes it as well (a request without a token uses the mapping itself). The refresh
reads the current settings, so a changed contact or a reload shows on the next request.

This module imports no aocd name and nothing from ``aoc_framework.users`` or the other
site modules when it is imported: importing ``aoc_framework.users`` runs the gateway,
which imports this module (research R-08). The settings and identification modules are
imported inside the functions that need them.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, cast

# Third-party packages
import urllib3

# Local application
from aoc_framework.site.gate import RequestGate

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from aoc_framework.site.settings import SiteSettings

USER_AGENT = "User-Agent"
CONNECT_TIMEOUT = 10.0  # seconds to open the connection
READ_TIMEOUT = 30.0  # seconds to wait for the site's answer
_MARK = "_site_policy_gate"


class _Pool:
    """The part of urllib3's pool manager the policy replaces."""

    headers: dict[str, str]
    connection_pool_kw: dict[str, object]


class _Client:
    """The parts of aocd's client the policy touches (a plain stand-in works too)."""

    pool_manager: _Pool
    _limiter: Callable[[], None]


def _current_settings() -> SiteSettings:
    """Return the settings in force (read from the files on the first call)."""
    # Imported here: this module imports no site module at import time (R-08).
    from aoc_framework.site.settings import current_settings  # noqa: PLC0415  # R-08

    return current_settings()


class IdentifiedHeaders(dict[str, str]):
    """A header mapping that keeps the ``User-Agent`` equal to the identification."""

    # Initialization
    def __init__(
        self,
        entries: Mapping[str, str],
        refresh: Callable[[dict[str, str]], None],
    ) -> None:
        """Copy ``entries``; ``refresh`` brings the ``User-Agent`` up to date.

        Args:
            entries: The headers to start from.
            refresh: Called with this mapping to make its ``User-Agent`` current.
        """
        super().__init__(entries)
        self.refresh = refresh

    # Dunder methods
    def __or__(  # type: ignore[override]  # narrower than dict's: a dict only
        self, other: dict[str, str]
    ) -> dict[str, str]:
        """Merge for one request, with the identification first made current."""
        self.refresh(self)
        return dict(self) | other


def install(
    client: object,
    gate: RequestGate | None = None,
    settings_source: Callable[[], SiteSettings] | None = None,
) -> RequestGate:
    """Put the policy on a client.

    Installing again with neither argument keeps the installation (and its gate) as it
    is; passing a ``gate`` or a ``settings_source`` replaces it. The client's pool also
    gets a bounded connect and read timeout, so a site that never answers ends a request
    with an error instead of holding it for ever.

    Args:
        client: aocd's HTTP client (or a stand-in with ``pool_manager.headers`` and a
            ``_limiter`` attribute).
        gate: The gate to use; by default one that reads its gap from the settings.
        settings_source: Returns the settings that decide the gap and the contact; by
            default the settings read from the files of the data folder.

    Returns:
        The gate that spaces the client's requests.
    """
    target = cast("_Client", client)
    existing = getattr(vars(target).get("_limiter"), _MARK, None)
    if existing is not None and gate is None and settings_source is None:
        return existing
    source = settings_source or _current_settings
    the_gate = gate or RequestGate(gap_provider=lambda: source().request_gap)

    def refresh(headers: dict[str, str]) -> None:
        """Make the ``User-Agent`` of ``headers`` the current identification."""
        # Imported here: this module imports no site module at import time (R-08).
        from aoc_framework.site.identity import user_agent  # noqa: PLC0415  # R-08

        agent = user_agent(contact_email=source().contact_email)
        if headers.get(USER_AGENT) != agent:
            headers[USER_AGENT] = agent

    def limiter() -> None:
        """Refresh the identification, then wait for the gate (aocd's one hook)."""
        refresh(target.pool_manager.headers)
        the_gate.wait()

    setattr(limiter, _MARK, the_gate)
    # aocd's pool has no timeout: a site that never answers would hold a request for
    # ever. Pools are made on the first request, after this, so they all get it.
    target.pool_manager.connection_pool_kw["timeout"] = urllib3.Timeout(
        connect=CONNECT_TIMEOUT, read=READ_TIMEOUT
    )
    target.pool_manager.headers = IdentifiedHeaders(
        entries=target.pool_manager.headers, refresh=refresh
    )
    target._limiter = limiter  # noqa: SLF001  # aocd's one hook, called by get and post
    return the_gate
