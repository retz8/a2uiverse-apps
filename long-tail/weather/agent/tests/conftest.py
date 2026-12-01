"""Every test runs with no network: a socket that tries to connect is refused."""

import socket
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(self: socket.socket, address: Any) -> None:
        raise OSError(f"The tests reach no network, and {address!r} was dialled")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
