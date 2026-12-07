"""The offline suite blocks external egress while keeping loopback usable."""

from __future__ import annotations

import socket

import pytest


def test_loopback_connection_is_allowed() -> None:
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    client = socket.socket()
    try:
        client.connect(("127.0.0.1", port))
    finally:
        client.close()
        server.close()


def test_external_connection_is_blocked() -> None:
    client = socket.socket()
    try:
        with pytest.raises(RuntimeError, match="External network egress blocked"):
            client.connect(("192.0.2.1", 80))
    finally:
        client.close()
