"""Weathervane's A2A server: its card and JSON-RPC, on one address."""

from __future__ import annotations

from typing import TYPE_CHECKING

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.processor import A2uiGenerator, CatalogConfig
from langchain_core.language_models import BaseChatModel

from . import prompts
from .card import agent_card
from .executor import WeathervaneExecutor
from .graph import build_graph
from .open_meteo import OpenMeteo

if TYPE_CHECKING:
    from starlette.applications import Starlette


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
    )
    return A2AStarletteApplication(agent_card=card, http_handler=handler).build()
