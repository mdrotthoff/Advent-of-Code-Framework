"""Integration tests: only loopback network access is allowed in tests."""

from __future__ import annotations

# Standard libraries
import socket
from typing import TYPE_CHECKING

# Third-party packages
import pytest
import urllib3
from pytest_socket import SocketConnectBlockedError

# Local application
# None

if TYPE_CHECKING:
    from pytest_httpserver import HTTPServer

# Documentation-range address (RFC 5737): never routable, never actually contacted.
EXTERNAL_ADDRESS = ("192.0.2.1", 80)


@pytest.mark.infrastructure
def test_loopback_http_server_is_reachable(httpserver: HTTPServer) -> None:
    """Show that loopback http server is reachable."""
    # Arrange
    httpserver.expect_request("/ping").respond_with_data("pong")

    # Act
    response = urllib3.request("GET", httpserver.url_for("/ping"))

    # Assert
    assert response.data == b"pong"


@pytest.mark.infrastructure
@pytest.mark.filterwarnings("ignore:A test tried to use socket:UserWarning")
def test_non_loopback_connection_is_blocked() -> None:
    """Show that non loopback connection is blocked."""
    # Act / Assert
    with pytest.raises(SocketConnectBlockedError):
        socket.create_connection(EXTERNAL_ADDRESS, timeout=1)
