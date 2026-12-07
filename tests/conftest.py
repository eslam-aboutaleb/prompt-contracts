"""Shared pytest fixtures and network-egress guards."""

from __future__ import annotations

import ipaddress
import socket
import urllib.request
from pathlib import Path
from typing import Any

import pytest


def _is_loopback(address: Any) -> bool:
    """Return True when the connect target stays inside the local machine."""
    if not isinstance(address, tuple) or not address:
        return False
    host = address[0]
    if not isinstance(host, str):
        return False
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def block_network_egress(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Block external network egress unless a test is marked ``live``.

    Loopback connections stay allowed: the adapter and documented-example tests run a
    local stub HTTP server, which is not network egress.
    """
    if request.node.get_closest_marker("live") is not None:
        return

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create_connection = socket.create_connection

    def _guarded_connect(self: Any, address: Any) -> Any:
        if _is_loopback(address):
            return real_connect(self, address)
        raise RuntimeError(
            f"External network egress blocked in offline test suite (attempted {address!r})"
        )

    def _guarded_connect_ex(self: Any, address: Any) -> Any:
        if _is_loopback(address):
            return real_connect_ex(self, address)
        raise RuntimeError(
            f"External network egress blocked in offline test suite (attempted {address!r})"
        )

    def _guarded_create_connection(address: Any, *args: Any, **kwargs: Any) -> Any:
        if _is_loopback(address):
            return real_create_connection(address, *args, **kwargs)
        raise RuntimeError(
            f"External network egress blocked in offline test suite (args={address!r})"
        )

    def _blocked_urlopen(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("External urllib.request.urlopen blocked in offline test suite")

    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _guarded_connect_ex)
    monkeypatch.setattr(socket, "create_connection", _guarded_create_connection)
    monkeypatch.setattr(urllib.request, "urlopen", _blocked_urlopen)


@pytest.fixture
def repo_root() -> Path:
    """Return the absolute path to the repository root."""
    return Path(__file__).resolve().parent.parent


@pytest.fixture
def examples_dir(repo_root: Path) -> Path:
    """Return the absolute path to ``examples/``."""
    return repo_root / "examples"
