"""Weathervane's A2A executor: one turn of a conversation, streamed in status updates.

A turn follows upstream A2UI's agent integration guide. The caller's A2UI extension and renderer
capabilities decide whether the turn draws A2UI. A press is read by the SDK's renderer-message
processor and handed to the graph as the next turn of the conversation. The model's text
stream goes through the SDK's stream parser, and each part it makes ready is sent in the
message of a status update.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from contextlib import aclosing

from a2a.helpers import new_task, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import AgentCard, Part, TaskState
from a2ui.a2a import (
    create_a2ui_parts,
    get_a2ui_data,
    get_a2ui_messages,
    renderer_capabilities_from_message,
    to_a2a_parts,
    try_activate_a2ui_extension,
)
from a2ui.core import A2uiError
from a2ui.core.schema import ProtocolVersion
from a2ui.parser import ResponsePart, ResponseStream
from a2ui.processor import A2uiGenerator, A2uiRequestProcessor
from a2ui.rpc import A2uiRendererActionMessage, RendererToAgentMessageProcessor
from a2ui.utils import RendererState
from langchain_core.messages import AIMessageChunk, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph

from .graph import TurnContext
from .open_meteo import CREDIT_TEXT, CREDIT_URL
from .tools import GET_FORECAST

logger = logging.getLogger(__name__)

NO_QUESTION = "Which place would you like the weather for?"
REJECTED = "Sorry, the weather couldn't be shown this time."
MODEL_FAILED = "Sorry, Weathervane couldn't answer just now. Please try again."
PLAIN_CREDIT = f"{CREDIT_TEXT} ({CREDIT_URL})"

_CREDIT_ADDRESS = "open-meteo.com"
_SURFACE_MESSAGES = ("createSurface", "updateComponents", "updateDataModel", "deleteSurface")


class _Rejected(Exception):
    """The stream parser rejected a block of the model's A2UI.

    `parts` holds what the parser made ready before the rejected block, which is sent.
    """

    def __init__(self, parts: list[Part]) -> None:
        super().__init__("A block of the model's A2UI was rejected")
        self.parts = parts


class _ModelRefused(Exception):
    """The model declined to answer."""


class WeathervaneExecutor(AgentExecutor):
    """Answers each A2A message with one turn of the graph."""

    def __init__(
        self, graph: CompiledStateGraph, card: AgentCard, generator: A2uiGenerator
    ) -> None:
        self._graph = graph
        self._card = card
        self._generator = generator
        self._states: dict[str, RendererState] = {}

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        if context.current_task is None:
            history = [context.message] if context.message is not None else []
            await event_queue.enqueue_event(
                new_task(
                    context.task_id,
                    context.context_id,
                    TaskState.TASK_STATE_SUBMITTED,
                    history=history,
                )
            )
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        sender = _Sender(updater)
        await updater.start_work()

        try:
            processor = self._negotiate(context, context.context_id)
            user_input, renderer_messages = await self._read_input(context, processor, sender)
            if user_input is not None:
                await self._answer(user_input, context.context_id, processor, sender)
            elif renderer_messages == 0:
                sender.hold_text(NO_QUESTION)
                await sender.flush_text()
        except _Rejected as rejected:
            logger.warning("The model's A2UI was rejected, so the turn ends", exc_info=True)
            await sender.send(rejected.parts)
            await sender.flush_text()
            await updater.failed(updater.new_agent_message([new_text_part(REJECTED)]))
            return
        except Exception:
            logger.exception("The turn failed")
            await updater.failed(updater.new_agent_message([new_text_part(MODEL_FAILED)]))
            return
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        await TaskUpdater(event_queue, context.task_id, context.context_id).cancel()

    def _negotiate(self, context: RequestContext, context_id: str) -> A2uiRequestProcessor | None:
        """The request's A2UI processor, or None when the caller offers no A2UI v1.0.

        A caller offers A2UI when it asks for the v1.0 extension and its message carries
        renderer capabilities for v1.0 that name the basic catalog. `a2a-sdk` 1.x keeps no
        record of an activated extension, so the version the helper returns is the activation.
        """
        if try_activate_a2ui_extension(context, self._card) != ProtocolVersion.V1_0:
            return None
        try:
            capabilities = renderer_capabilities_from_message(context.message, ProtocolVersion.V1_0)
            if capabilities is None:
                return None
            probe = self._generator.create_processor(capabilities)
        except A2uiError as error:
            logger.info("The caller's A2UI capabilities can't be used: %s", error)
            return None
        state = self._states.get(context_id)
        if state is None or not probe.accepts_state(state):
            state = probe.create_state()
            self._states[context_id] = state
        return self._generator.create_processor(capabilities, state=state)

    async def _read_input(
        self,
        context: RequestContext,
        processor: A2uiRequestProcessor | None,
        sender: _Sender,
    ) -> tuple[str | None, int]:
        """The turn's input for the graph, and how many renderer messages the request held.

        A press becomes the graph's input as the JSON of its action message, as step 4 of
        upstream's guide has it. Otherwise the input is the message's text.
        """
        action_input: str | None = None

        def on_action(action: A2uiRendererActionMessage) -> None:
            nonlocal action_input
            payload = action.model_dump(mode="json", by_alias=True, exclude_unset=True)
            action_input = json.dumps(payload)

        renderer_messages = 0
        if processor is not None and context.message is not None:
            rpc = RendererToAgentMessageProcessor(
                processor.active_catalogs,
                on_action=on_action,
                on_error=lambda report: logger.warning("The renderer reported: %s", report.error),
            )
            for message in get_a2ui_messages(context.message):
                renderer_messages += 1
                try:
                    result = await rpc.process_message(message)
                except A2uiError as error:
                    logger.warning("A message from the renderer was not read: %s", error)
                    continue
                if result.replies:
                    await sender.send(create_a2ui_parts(result.replies))

        if action_input is not None:
            return action_input, renderer_messages
        text = context.get_user_input().strip()
        return (text or None), renderer_messages

    async def _answer(
        self,
        user_input: str,
        context_id: str,
        processor: A2uiRequestProcessor | None,
        sender: _Sender,
    ) -> None:
        """Runs the graph on the input and sends its answer as it streams."""
        stream = processor.open_stream() if processor is not None else None
        forecast_shown = False
        model_call: str | None = None
        events = self._graph.astream(
            {"messages": [HumanMessage(user_input)]},
            {"configurable": {"thread_id": context_id}},
            context=TurnContext(a2ui=stream is not None),
            stream_mode="messages",
        )
        async with aclosing(events):
            async for message, _ in events:
                if isinstance(message, ToolMessage):
                    forecast_shown = forecast_shown or _is_forecast(message)
                    continue
                if not isinstance(message, AIMessageChunk):
                    continue
                if message.response_metadata.get("stop_reason") == "refusal":
                    raise _ModelRefused()
                text = message.text
                if not text:
                    continue
                if model_call is not None and message.id != model_call:
                    # The text of two model calls, either side of a tool call, is not one run.
                    if stream is not None and not stream.is_in_block:
                        await sender.send(_feed(stream, "\n"))
                    await sender.flush_text()
                model_call = message.id
                if stream is None:
                    sender.hold_text(text)
                else:
                    await sender.send(_feed(stream, text))

        if stream is not None:
            await sender.send(_close(stream))
            await sender.flush_text()
            sender.check_credit()
        else:
            await sender.flush_text()
            if forecast_shown:
                sender.hold_text(PLAIN_CREDIT)
                await sender.flush_text()


class _Sender:
    """Sends a turn's parts in status updates.

    A2UI parts go out as soon as the parser makes them ready, the parts of one batch in one
    message. Text is held and sent whole at the next A2UI part, at the end of a model call
    and at the end of the turn, so a sentence arrives as one part.
    """

    def __init__(self, updater: TaskUpdater) -> None:
        self._updater = updater
        self._text: list[str] = []
        self._surfaces: dict[str, list[str]] = {}

    def hold_text(self, text: str) -> None:
        self._text.append(text)

    async def flush_text(self) -> None:
        text = "".join(self._text).strip()
        self._text.clear()
        if text:
            await self._publish([new_text_part(text)])

    async def send(self, parts: Sequence[Part]) -> None:
        pending: list[Part] = []
        for part in parts:
            if part.HasField("text"):
                await self._publish(pending)
                pending = []
                self.hold_text(part.text)
            else:
                if self._text:
                    await self._publish(pending)
                    pending = []
                    await self.flush_text()
                self._record(part)
                pending.append(part)
        await self._publish(pending)

    def check_credit(self) -> None:
        """Logs a warning for each surface of the turn sent without Open-Meteo's address."""
        for surface_id, messages in self._surfaces.items():
            if not any(_CREDIT_ADDRESS in message for message in messages):
                logger.warning(
                    "Surface %s was sent without the Open-Meteo credit, which its data needs",
                    surface_id,
                )

    def _record(self, part: Part) -> None:
        data = get_a2ui_data(part)
        if data is None:
            return
        for kind in _SURFACE_MESSAGES:
            body = data.get(kind)
            if isinstance(body, dict) and isinstance(body.get("surfaceId"), str):
                surface_id = body["surfaceId"]
                if kind == "deleteSurface":
                    self._surfaces.pop(surface_id, None)
                else:
                    self._surfaces.setdefault(surface_id, []).append(json.dumps(data))

    async def _publish(self, parts: list[Part]) -> None:
        if parts:
            await self._updater.update_status(
                TaskState.TASK_STATE_WORKING, self._updater.new_agent_message(parts)
            )


def _feed(stream: ResponseStream[ResponsePart], text: str) -> list[Part]:
    """The parts a chunk makes ready. A rejected block ends the turn, after what was ready."""
    try:
        return to_a2a_parts(stream.feed(text), ProtocolVersion.V1_0)
    except A2uiError as error:
        raise _Rejected(_partial(error)) from error


def _close(stream: ResponseStream[ResponsePart]) -> list[Part]:
    try:
        return to_a2a_parts(stream.close(), ProtocolVersion.V1_0)
    except A2uiError as error:
        raise _Rejected(_partial(error)) from error


def _partial(error: A2uiError) -> list[Part]:
    partial: list[ResponsePart] = list(getattr(error, "partial_results", None) or [])
    return to_a2a_parts(partial, ProtocolVersion.V1_0)


def _is_forecast(message: ToolMessage) -> bool:
    """Whether a tool result is a forecast, which is shown with the credit."""
    if message.name != GET_FORECAST or not isinstance(message.content, str):
        return False
    try:
        result = json.loads(message.content)
    except ValueError:
        return False
    return isinstance(result, dict) and "credit" in result
