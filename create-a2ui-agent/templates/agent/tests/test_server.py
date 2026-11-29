import re

from starlette.testclient import TestClient

from a2ui_agent_kit.catalog import catalog_context
from a2ui_agent_kit.server import CORS_ORIGIN_REGEX, build_agent_card, build_app

from app.config import CONFIG


def jsonrpc_url(card: dict) -> str:
    """The address the card lists JSON-RPC at, found by its binding, whichever path comes first."""
    return next(i["url"] for i in card["supportedInterfaces"] if i["protocolBinding"] == "JSONRPC")


def test_default_port_is_the_app_port():
    assert CONFIG.default_port == __PORT__
    assert CONFIG.default_grpc_port == __GRPC_PORT__


def test_cors_regex_allows_localhost_and_devtunnel_but_not_arbitrary():
    pattern = re.compile(CORS_ORIGIN_REGEX)
    assert pattern.fullmatch("http://localhost:5173")
    assert pattern.fullmatch("https://a1b2c3d4-5173.asse.devtunnels.ms")
    assert not pattern.fullmatch("https://evil.com")


def test_agent_card_advertises_streaming_and_the_a2ui_extension():
    card = build_agent_card(CONFIG, "http://localhost:__PORT__")
    assert card.capabilities.streaming is True
    (a2ui_ext,) = card.capabilities.extensions
    assert a2ui_ext.uri == "https://a2ui.org/a2a-extension/a2ui/v1.0"
    assert list(a2ui_ext.params["supportedCatalogIds"]) == catalog_context(CONFIG).supported_catalog_ids()


def test_build_app_defaults_card_url_to_host_port():
    app = build_app(CONFIG, "deterministic", "localhost", CONFIG.default_port)
    with TestClient(app) as client:
        resp = client.get("/.well-known/agent-card.json")
    assert resp.status_code == 200
    assert jsonrpc_url(resp.json()) == f"http://localhost:{CONFIG.default_port}"


def test_build_app_advertises_base_url_override():
    app = build_app(
        CONFIG, "deterministic", "localhost", CONFIG.default_port, base_url="https://tunnel.example"
    )
    with TestClient(app) as client:
        resp = client.get("/.well-known/agent-card.json")
    assert resp.status_code == 200
    assert jsonrpc_url(resp.json()) == "https://tunnel.example"
