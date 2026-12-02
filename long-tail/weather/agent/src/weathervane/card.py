"""Weathervane's agent card: one skill, A2UI v1.0 in the basic catalog, A2A 1.0 over JSON-RPC."""

from __future__ import annotations

from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from a2ui.a2a import A2UI_MIME_TYPE, get_a2ui_agent_extension
from a2ui.core.schema import ProtocolVersion

VERSION = "0.2.0"

EXAMPLES = [
    "What's the weather in Seoul this week?",
    "Will it rain in Lisbon on Saturday?",
    "How warm is it in Nairobi right now?",
]


def agent_card(url: str, catalog_id: str) -> AgentCard:
    """The card, served at `url`, painting in the catalog `catalog_id` names."""
    return AgentCard(
        name="Weathervane",
        description="The weather for any place you name, now and for the week ahead.",
        supported_interfaces=[
            AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="1.0")
        ],
        version=VERSION,
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain", A2UI_MIME_TYPE],
        capabilities=AgentCapabilities(
            streaming=True,
            extensions=[
                get_a2ui_agent_extension(ProtocolVersion.V1_0, supported_catalog_ids=[catalog_id])
            ],
        ),
        skills=[
            AgentSkill(
                id="weather_forecast",
                name="Weather forecast",
                description=(
                    "The weather right now and the forecast for the days ahead, "
                    "for any place you name."
                ),
                tags=["weather", "forecast"],
                examples=EXAMPLES,
            )
        ],
    )
