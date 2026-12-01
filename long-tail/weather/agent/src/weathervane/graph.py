"""The LangGraph agent: Claude with the two tools, its conversations kept in memory."""

from __future__ import annotations

from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from .open_meteo import OpenMeteo
from .tools import make_tools

DEFAULT_MODEL = "claude-sonnet-5-5"


@dataclass(frozen=True)
class TurnContext:
    """What the graph is told about one turn: whether its caller draws A2UI."""

    a2ui: bool


def build_model(model_id: str) -> BaseChatModel:
    """Claude, streamed, with nothing retried.

    Thinking is left at the model's default, adaptive. `temperature` is never sent, since
    Claude Sonnet 5.5 refuses any value but its default.
    """
    return ChatAnthropic(
        model=model_id,
        max_tokens=16000,
        streaming=True,
        max_retries=0,
        output_config={"effort": "medium"},
    )


def build_graph(
    model: BaseChatModel, open_meteo: OpenMeteo, *, a2ui_prompt: str, plain_prompt: str
) -> CompiledStateGraph:
    """LangChain's ready-made agent over the two tools.

    Each turn runs under the system prompt its caller calls for, and the conversation is kept
    by LangGraph's in-memory checkpointer under the thread id the turn names.
    """

    @dynamic_prompt
    def system_prompt(request: ModelRequest) -> str:
        return a2ui_prompt if request.runtime.context.a2ui else plain_prompt

    return create_agent(
        model,
        tools=make_tools(open_meteo),
        middleware=[system_prompt],
        context_schema=TurnContext,
        checkpointer=InMemorySaver(),
    )
