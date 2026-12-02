"""What the tests drive Weathervane with: a scripted model, Open-Meteo's canned answers, and a
caller speaking A2A 1.0 over JSON-RPC to the server's own app.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator, Iterator, Sequence
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path
from typing import Any

import httpx
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field

from weathervane.open_meteo import OpenMeteo
from weathervane.server import build_app

BASIC_CATALOG_ID = BasicCatalog(ProtocolVersion.V1_0).catalog_id
A2UI_EXTENSION = "https://a2ui.org/a2a-extension/a2ui/v1.0"
A2UI_MIME_TYPE = "application/a2ui+json"
CARD_URL = "http://localhost:13001/"

_OPEN_METEO = Path(__file__).parent / "open_meteo"
_CHUNK = 7
_call_ids = count(1)


class ScriptedModel(BaseChatModel):
    """A chat model that answers each call with the next reply of its script.

    A reply's text is streamed a few characters at a time and its tool calls as tool-call
    chunks, as a real model streams them. An exception in the script is raised by its call.
    `calls` keeps the messages each call was handed.
    """

    script: list[Any]
    calls: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> ScriptedModel:
        return self

    def _next(self, messages: list[BaseMessage]) -> AIMessage:
        self.calls.append(list(messages))
        if not self.script:
            raise AssertionError("The model was called more often than the script allows")
        reply = self.script.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._next(messages))])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        yield from _chunks(self._next(messages))

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        for chunk in _chunks(self._next(messages)):
            yield chunk


def _chunks(reply: AIMessage) -> Iterator[ChatGenerationChunk]:
    text = reply.content if isinstance(reply.content, str) else ""
    for start in range(0, len(text), _CHUNK):
        yield ChatGenerationChunk(message=AIMessageChunk(content=text[start : start + _CHUNK]))
    if reply.tool_calls:
        yield ChatGenerationChunk(
            message=AIMessageChunk(
                content="",
                tool_call_chunks=[
                    {
                        "name": call["name"],
                        "args": json.dumps(call["args"]),
                        "id": call["id"],
                        "index": index,
                    }
                    for index, call in enumerate(reply.tool_calls)
                ],
            )
        )
    if reply.response_metadata:
        yield ChatGenerationChunk(
            message=AIMessageChunk(content="", response_metadata=reply.response_metadata)
        )


def calls_tool(tool: str, /, **args: Any) -> AIMessage:
    """A reply that calls one tool with the arguments given."""
    return AIMessage(
        content="", tool_calls=[{"name": tool, "args": args, "id": f"call_{next(_call_ids)}"}]
    )


def says(text: str) -> AIMessage:
    """A reply of text alone."""
    return AIMessage(content=text)


@dataclass
class OpenMeteoStub:
    """Answers Open-Meteo's two endpoints from canned responses, or fails to connect."""

    reachable: bool = True
    requests: list[httpx.Request] = field(default_factory=list)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if not self.reachable:
            raise httpx.ConnectError("Connection refused", request=request)
        params = request.url.params
        if request.url.host == "geocoding-api.open-meteo.com":
            known = params["name"].lower() == "seoul"
            return _canned("search_seoul.json" if known else "search_none.json")
        if request.url.host == "api.open-meteo.com":
            if "start_date" in params:
                return _canned(f"hours_seoul_{params['start_date']}.json")
            return _canned("forecast_seoul.json")
        return httpx.Response(404)


def _canned(name: str) -> httpx.Response:
    return httpx.Response(200, json=json.loads((_OPEN_METEO / name).read_text()))


@dataclass
class Answer:
    """The events of one streamed answer, each a stream response holding one of `task`,
    `message`, `statusUpdate` and `artifactUpdate`."""

    events: list[dict[str, Any]]

    @property
    def context_id(self) -> str:
        [first] = self.events[0].values()
        return first["contextId"]

    @property
    def final_state(self) -> str:
        return self.events[-1]["statusUpdate"]["status"]["state"]

    @property
    def final_text(self) -> str:
        message = self.events[-1]["statusUpdate"]["status"].get("message") or {"parts": []}
        return "".join(part.get("text", "") for part in message["parts"])

    def parts(self) -> list[dict[str, Any]]:
        """Every part of every status update's message, in order."""
        return [
            part
            for event in self.events
            if "statusUpdate" in event and event["statusUpdate"]["status"].get("message")
            for part in event["statusUpdate"]["status"]["message"]["parts"]
        ]

    def a2ui(self) -> list[dict[str, Any]]:
        """The A2UI messages sent, one per data part marked as A2UI."""
        return [
            part["data"]
            for part in self.parts()
            if "data" in part
            and (part.get("metadata") or {}).get("mimeType") == A2UI_MIME_TYPE
            and part.get("mediaType") == A2UI_MIME_TYPE
        ]

    def texts(self) -> list[str]:
        return [part["text"] for part in self.parts() if "text" in part]

    def artifacts(self) -> list[dict[str, Any]]:
        return [event for event in self.events if "artifactUpdate" in event]


class Agent:
    """Weathervane's app with a scripted model, spoken to over JSON-RPC."""

    def __init__(self, script: list[Any], open_meteo: OpenMeteoStub | None = None) -> None:
        self.model = ScriptedModel(script=script)
        self.open_meteo = open_meteo or OpenMeteoStub()
        self.app = build_app(CARD_URL, self.model, OpenMeteo(self.open_meteo.transport()))

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://localhost:13001"
        )

    async def card(self) -> dict[str, Any]:
        async with self.client() as client:
            response = await client.get("/.well-known/agent-card.json")
            response.raise_for_status()
            return response.json()

    async def ask(
        self,
        parts: list[dict[str, Any]],
        *,
        context_id: str | None = None,
        extension: bool = True,
        capabilities: bool = True,
    ) -> Answer:
        """Sends one message with `SendStreamingMessage` and reads the answer to its end."""
        message: dict[str, Any] = {
            "role": "ROLE_USER",
            "messageId": str(uuid.uuid4()),
            "parts": parts,
        }
        if context_id is not None:
            message["contextId"] = context_id
        if capabilities:
            message["metadata"] = {
                "a2uiRendererCapabilities": {"1.0": {"supportedCatalogIds": [BASIC_CATALOG_ID]}}
            }
        headers = {"A2A-Version": "1.0"}
        if extension:
            headers["A2A-Extensions"] = A2UI_EXTENSION
        body = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "SendStreamingMessage",
            "params": {"message": message},
        }
        events: list[dict[str, Any]] = []
        async with (
            self.client() as client,
            client.stream("POST", "/", json=body, headers=headers) as response,
        ):
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    payload = json.loads(line.removeprefix("data:"))
                    assert "error" not in payload, payload
                    events.append(payload["result"])
        return Answer(events)


def text_part(text: str) -> dict[str, Any]:
    return {"text": text}


def press_part(action: dict[str, Any]) -> dict[str, Any]:
    """A press, as a renderer sends it: one A2UI message in a data part marked as A2UI."""
    return {
        "data": {"version": "1.0", "action": action},
        "metadata": {"mimeType": A2UI_MIME_TYPE},
        "mediaType": A2UI_MIME_TYPE,
    }
