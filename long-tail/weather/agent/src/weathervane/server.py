"""Weathervane's A2A server: its card and A2A 1.0 over JSON-RPC, on one address."""

from __future__ import annotations

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.processor import A2uiGenerator, CatalogConfig
from langchain_core.language_models import BaseChatModel
from starlette.applications import Starlette

from . import prompts
from .card import agent_card
from .executor import WeathervaneExecutor
from .graph import build_graph
from .open_meteo import OpenMeteo


def build_app(url: str, model: BaseChatModel, open_meteo: OpenMeteo) -> Starlette:
    """The app serving the card at `/.well-known/agent-card.json` and JSON-RPC at `/`."""
    basic = BasicCatalog(ProtocolVersion.V1_0)
    generator = A2uiGenerator(catalogs=[CatalogConfig(catalog=basic)])
    snippet = generator.create_processor(
        {"1.0": {"supportedCatalogIds": [basic.catalog_id]}}
    ).prompt_snippet
    graph = build_graph(
        model,
        open_meteo,
        a2ui_prompt=prompts.a2ui_prompt(snippet),
        plain_prompt=prompts.plain_prompt(),
    )
    card: AgentCard = agent_card(url, basic.catalog_id)
    handler = DefaultRequestHandler(
        agent_executor=WeathervaneExecutor(graph, card, generator),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    return Starlette(
        routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, rpc_url="/")]
    )
