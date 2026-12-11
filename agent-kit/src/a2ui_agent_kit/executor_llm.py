"""Live AgentExecutor: stream parsed A2UI to the renderer, validate at end, retry on failure.

Catalog validation, the question policy, and the debug-dump anchor all come from the
app's config — the catalog and the policy from the catalog line the turn is painted in
(a2uiverse task-15.7); the streaming/retry machinery is vendor-free. Every request is answered
in v1.0, stamped on every A2UI part (a2uiverse task-21.16 decision 2).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import time

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import Part, TaskState
from a2ui.constants import DEFAULT_PROGRESSIVE_KEYS
from a2ui.core import A2uiParseError
from a2ui.inference_formats import to_message_dicts
from a2ui.inference_formats.direct_json import DirectJsonParser, read_json
from a2ui.parser import A2uiPart, ErrorPart, RawA2uiPart, StreamPart

from a2ui_agent_kit.catalog_lines import (
    SurfaceCatalogs,
    Turn,
    advertised_catalog_ids,
    bind_turn_line,
    catalog_lines,
    paint_in,
    unbind_turn_line,
)
from a2ui_agent_kit.config import AgentAppConfig, FillData
from a2ui_agent_kit.local_time import bind_time_zone, time_zone_stated, unbind_time_zone
from a2ui_agent_kit.measurement import TurnMeasurement, bind_measurement, unbind_measurement
from a2ui_agent_kit.modes import model_effort, model_name
from a2ui_agent_kit.paint_meta import PaintTitleTagFilter, create_paint_meta_part
from a2ui_agent_kit.recorder import RECORD_DIR_ENV, create_recorder
from a2ui_agent_kit.responder import LlmResponder, ModelTurnError
from a2ui_agent_kit.sign_in import (
    AuthRequired,
    VendorSignInEnded,
    auth_required_message,
    bind_account,
    current_account,
    unbind_account,
)
from a2ui_agent_kit.versions import ALLOWED_MESSAGES, extract_action, stamped_part
from a2ui_agent_kit.wire import first_text, message_metadata, open_task, text_part

logger = logging.getLogger(__name__)


# The A2A message-metadata key under which the renderer reports the current data model of
# its sendDataModel-flagged surfaces, the only key the data model is read from (a2uiverse
# task-21.13 decision 2). `a2ui-agent-sdk` holds no constant for it.
RENDERER_DATA_MODEL_KEY = "a2uiRendererDataModel"
MAX_ATTEMPTS = 2  # one initial + one retry; tunable (spec decision 6)
APOLOGY_TEXT = (
    "Sorry — I couldn't compose a valid interface for that request. Please try rephrasing."
)
UNAVAILABLE_TEXT = (
    "Sorry — the language model is temporarily unavailable. Please try again in a moment."
)
# Retry correction for a Gemini turn aborted with finish_reason=MALFORMED_FUNCTION_CALL
# (the model emitted tool-call syntax the API could not parse; zero output). An
# unchanged retry fails identically — this names the actual failure and the way out.
MALFORMED_CALL_CORRECTION = (
    "Your previous turn ended in a malformed function call and produced no output. "
    "Call exactly one tool per turn, passing arguments as plain JSON values; once "
    "the tool results are in, compose the A2UI surface."
)
# Told to the model when the action's surface is in a catalog id the turn cannot paint in:
# the turn falls to the newest advertised line, as a fresh surface (a2uiverse task-15.7).
FRESH_SURFACE = (
    "The surface this action came from can no longer be changed: answer with a new surface, "
    "created under a surface id of its own, and leave that surface as it is."
)


def _extract_text(context: RequestContext) -> str:
    return first_text(context.message) or ""


def _frame_action_prompt(action: dict) -> str:
    """Frames a resolved A2UI action as a model turn asking for the next surface.

    An action arrives with no natural-language prompt, so the model is handed the
    action name plus its resolved context values and told to compose the resulting
    view — feeding the same stream/validate/retry loop the text path uses.
    """
    name = action.get("name") or "(unnamed)"
    context_values = action.get("context") or {}
    lines = [
        f'The user activated the "{name}" action on the current surface. '
        "Compose the next surface in response to this action.",
    ]
    if context_values:
        lines.append("The action carried these resolved context values:")
        for key, value in context_values.items():
            lines.append(f"- {key}: {value!r}")
    else:
        lines.append("The action carried no additional context.")
    return "\n".join(lines)


def _extract_renderer_data_model(context: RequestContext) -> dict | None:
    """Returns the renderer-reported surfaces map ({surfaceId: dataModel}), or None.

    Surfaces created with sendDataModel: true make the renderer attach its current data
    model — including local edits the agent never saw, like checkbox selections — to
    every message it sends, as metadata["a2uiRendererDataModel"] = {version, surfaces}.
    """
    payload = message_metadata(context.message).get(RENDERER_DATA_MODEL_KEY)
    surfaces = payload.get("surfaces") if isinstance(payload, dict) else None
    if isinstance(surfaces, dict) and surfaces:
        return surfaces
    return None


def _frame_renderer_data_model(surfaces: dict) -> str:
    return (
        "\n\nCurrent data model of the surface(s) the user is looking at, as "
        "reported by the renderer (reflects the user's local edits, e.g. "
        "selections):\n" + json.dumps(surfaces)
    )


def _resolve_prompt(context: RequestContext, action: dict | None) -> str:
    """Resolves the incoming message to a model prompt: text first, then its action.

    `action` is the A2UI action the message carries, when it is stamped `"1.0"`.
    The renderer ships a component action as one DataPart shaped
    `{version, action: {name, surfaceId, sourceComponentId, context, ...}}`, its `context`
    already resolved to concrete values.

    Returns "" when the message carries neither usable text nor an A2UI action; the
    executor turns that into a plain-text apology rather than calling the model with
    an empty prompt (which the provider rejects). A renderer-reported data model riding
    the message metadata is framed onto the prompt, so the model sees the UI state
    the user is acting on.
    """
    prompt = _extract_text(context)
    if not prompt and action is not None:
        prompt = _frame_action_prompt(action)
    if not prompt:
        return ""
    surfaces = _extract_renderer_data_model(context)
    if surfaces:
        prompt += _frame_renderer_data_model(surfaces)
    return prompt


def _require_allowed_messages(payload: list[dict]) -> None:
    """Raises on a message other than the four the model is allowed, naming what it wrote
    (a2uiverse task-21.16 decision 5)."""
    for message in payload:
        kinds = [key for key in message if key != "version"] if isinstance(message, dict) else []
        if not kinds or any(kind not in ALLOWED_MESSAGES for kind in kinds):
            written = ", ".join(kinds) if kinds else "a message of no kind"
            raise ValueError(
                f"the response carries {written}: answer with "
                f"{', '.join(ALLOWED_MESSAGES[:-1])} and {ALLOWED_MESSAGES[-1]} messages alone"
            )


def _message_key(message: object) -> tuple[str, str] | None:
    """The (surface id, message kind) an A2UI message carries, or None for anything else."""
    if not isinstance(message, dict):
        return None
    for kind in ALLOWED_MESSAGES:
        block = message.get(kind)
        if isinstance(block, dict) and isinstance(block.get("surfaceId"), str):
            return block["surfaceId"], kind
    return None


def _require_fresh_surface(payload: list[dict], surface_id: str) -> None:
    """Raises unless the turn paints a surface of its own and leaves `surface_id` alone."""
    touched = any((key := _message_key(m)) is not None and key[0] == surface_id for m in payload)
    created = any(isinstance(m, dict) and "createSurface" in m for m in payload)
    if touched or not created:
        raise ValueError(
            f"the surface the action came from ({surface_id!r}) can no longer be changed: "
            "answer with a new surface, created under a surface id of its own, and leave "
            f"{surface_id!r} as it is"
        )


def _collect_payload(parser: DirectJsonParser, accumulated: str) -> list[dict]:
    """Extracts the full A2UI message list from the accumulated model text, as written.

    Read with the parser's own JSON reader and left unjudged: the kit's checks rule on it.
    Returns an empty list when the response carries no A2UI block, or one that never closed
    or is not JSON; the executor treats an empty payload as a failed attempt.
    """
    payload: list[dict] = []
    for raw in parser.unwrap(accumulated):
        if not isinstance(raw.part, RawA2uiPart):
            continue
        if not raw.is_final:
            return []
        try:
            data = read_json(raw.part.a2ui_raw)
        except ValueError:
            return []
        payload.extend(data if isinstance(data, list) else [data])
    return payload


class _StreamFilter:
    """What one turn's stream sends of its parses, across the turn's attempts (a2uiverse
    task-16.2 decision 3).

    The parser emits a message whole each time it grows and knows nothing of an earlier
    attempt; the renderer keeps everything the turn sent. So a surface the turn created stays
    created and a retry's createSurface for it is dropped; a component goes out only when it
    is new or changed since it was last sent, so a growing updateComponents streams what it
    added and a retry patches the surface in place rather than wiping and redrawing it; a
    data model value goes again only when it changed. A message for a surface the turn has
    not created — an update or a delete to an earlier turn's surface — is held back: the turn
    sends it whole once the response validates (a2uiverse task-12.13 decision 45).

    The stream may stop short of what the turn validates — the parser judges the model's
    text as written, the kit the payload painted in the turn's catalog id — so a valid turn
    ends with `flush`, which sends whatever of the validated payload the renderer still lacks.
    """

    def __init__(self, fill: FillData | None = None) -> None:
        # The app's fill (`AgentAppConfig.fill_data`), applied before anything is compared.
        self._fill = fill
        # Surfaces the turn created, by id.
        self.created: set[str] = set()
        # What the stream has sent, by (surface id, message kind).
        self.streamed: set[tuple[str, str]] = set()
        self._components: dict[str, dict[str, str]] = {}
        self._data: dict[tuple[str, str], str] = {}

    def admit(self, message: dict) -> dict | None:
        """The part of `message` the renderer does not hold yet, or None when it holds it all."""
        if self._fill is not None:
            message = self._fill(message)
        key = _message_key(message)
        if key is None:
            return None
        surface_id, kind = key
        if kind == "createSurface":
            if surface_id in self.created:
                return None
            self.created.add(surface_id)
        elif surface_id not in self.created:
            return None
        elif kind == "updateComponents":
            update = message["updateComponents"]
            sent = self._components.setdefault(surface_id, {})
            fresh = []
            for component in update.get("components") or []:
                component_id = component.get("id") if isinstance(component, dict) else None
                encoded = json.dumps(component, sort_keys=True)
                if isinstance(component_id, str):
                    if sent.get(component_id) == encoded:
                        continue
                    sent[component_id] = encoded
                fresh.append(component)
            if not fresh:
                return None
            message = {**message, "updateComponents": {**update, "components": fresh}}
        elif kind == "updateDataModel":
            update = message["updateDataModel"]
            slot = (surface_id, update.get("path") or "/")
            encoded = json.dumps(update, sort_keys=True)
            if self._data.get(slot) == encoded:
                return None
            self._data[slot] = encoded
        elif kind == "deleteSurface":
            # The surface is gone from the renderer: a create after it is a new surface.
            self.created.discard(surface_id)
            self._components.pop(surface_id, None)
            self._data = {slot: v for slot, v in self._data.items() if slot[0] != surface_id}
        self.streamed.add(key)
        return message

    def flush(self, payload: list[dict]) -> list[dict]:
        """What the renderer still lacks of a validated payload, in order: what the turn's own
        surfaces gained since the stream last sent, and every message the stream held back,
        whole."""
        unsent: list[dict] = []
        for message in payload:
            key = _message_key(message)
            if key is None:
                continue
            surface_id, kind = key
            if kind == "createSurface" or surface_id in self.created:
                if (admitted := self.admit(message)) is not None:
                    unsent.append(admitted)
            elif key not in self.streamed:
                unsent.append(message)
        return unsent


class LlmAgentExecutor(AgentExecutor):
    """Streams parsed A2UI parts, validates the complete surface, retries on failure.

    Stream-first / validate-at-end / retry-and-restream (spec decision 6): each parsed
    part is emitted to the renderer as it arrives while the raw response accumulates; the
    complete payload is validated at the end; on failure the model is re-run with the
    validation error (up to `max_attempts` total); exhaustion yields a plain-text apology.
    """

    def __init__(
        self,
        responder: LlmResponder,
        config: AgentAppConfig,
        max_attempts: int = MAX_ATTEMPTS,
        recorder=None,
    ):
        self._responder = responder
        self._sign_in = config.sign_in
        self._app_name = config.name
        self._fill_data = config.fill_data
        self._max_attempts = max_attempts
        self._lines = catalog_lines(config)
        self._surfaces = SurfaceCatalogs()
        # Each conversation's last stated zone: a press carries no words (local_time).
        self._zones: dict[str, str] = {}
        # The conditions the agent runs under, resolved as modes.py resolves them for the
        # agent it builds, stamped on every recorded turn (a2uiverse task-17.3 decision 5).
        self._model = model_name(config)
        self._effort = model_effort(config)
        # Off unless A2UI_RECORD_DIR is set; see recorder.py. Injectable so tests arm
        # it without touching the environment.
        self._recorder = recorder or create_recorder(os.environ.get(RECORD_DIR_ENV))
        # Debug dumps, anchored to the app dir (gitignored there). failed_stream: the
        # model text a failed attempt died on — without it the response is discarded
        # with the attempt. surface: the latest SUCCESSFUL turn's payload — a valid
        # surface is discarded once streamed, and rendered pixels cannot say whether a
        # row carries an action or what a binding resolves to.
        self._failed_stream_dump = config.app_dir / "failed_stream.dump.txt"
        self._surface_dump = config.app_dir / "surface.dump.json"

    def _reset_failed_stream_dump(self) -> None:
        """Clears the dump at the start of a request, so it only ever holds the latest one."""
        with contextlib.suppress(OSError):
            self._failed_stream_dump.unlink(missing_ok=True)

    def _dump_surface(self, payload: list[dict]) -> None:
        """Writes the surface a successful turn produced, for inspection between rounds.

        Best-effort: a dump that cannot be written must never fail an otherwise good turn.
        """
        with contextlib.suppress(OSError, TypeError, ValueError):
            self._surface_dump.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _dump_failed_stream(self, accumulated: str, attempt: int, err: Exception) -> None:
        """Appends the model text a failed attempt produced, for post-hoc diagnosis.

        Appends rather than overwrites so a request whose attempts all fail keeps every
        attempt's response side by side — the sequence is what shows whether the model is
        repeating one mistake or drifting between several.

        Best-effort: a dump that cannot be written must never take down the attempt's
        error handling, which is already running on a failure path.
        """
        try:
            with self._failed_stream_dump.open("a", encoding="utf-8") as fh:
                fh.write(
                    f"=== attempt {attempt} failed with {type(err).__name__}: {err}\n"
                    f"--- raw model response ({len(accumulated)} chars) ---\n"
                    f"{accumulated}\n\n"
                )
        except OSError:  # read-only fs, missing dir — diagnosis is not worth a crash
            logger.debug("could not write %s", self._failed_stream_dump, exc_info=True)

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        # The request's signed-in account, for the scope check and the per-account
        # toolset, for this run only.
        bound = bind_account(context, self._sign_in)
        # The person's zone, as this request states it or its conversation last did.
        stated = time_zone_stated(_extract_text(context))
        if stated is not None and context.context_id:
            self._zones[context.context_id] = stated
        zone = bind_time_zone(stated or self._zones.get(context.context_id or ""))
        try:
            await self._execute(context, event_queue)
        finally:
            unbind_time_zone(zone)
            unbind_account(bound)

    async def _execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        action = extract_action(context.message)
        prompt = _resolve_prompt(context, action)
        # An action message carries no text; that is what distinguishes the two drivers
        # of a paint on the wire, and the fixture records which one it was.
        kind = "surface-action" if action is not None and not _extract_text(context) else "utterance"

        updater = await open_task(context, event_queue)

        if not prompt:
            # Neither usable text nor an A2UI action: apologize in plain text instead
            # of calling the model with an empty prompt (which the provider rejects).
            logger.info(
                "execute: empty message (no text or action) for task=%s; apologizing",
                updater.task_id,
            )
            await updater.update_status(
                TaskState.TASK_STATE_COMPLETED,
                updater.new_agent_message([text_part(APOLOGY_TEXT)])
            )
            return

        # The line the turn is painted in: an action on a surface the kit created is written
        # in that surface's id, while a line holds it and the renderer renders it.
        pressed = action.get("surfaceId") if kind == "surface-action" else None
        turn = self._lines.choose(
            advertised_catalog_ids(context.message),
            self._surfaces.catalog_of(updater.context_id, pressed),
        )
        if turn is None:
            # A renderer rendering neither of the app's ids gets no UI, and no model call.
            await updater.update_status(
                TaskState.TASK_STATE_COMPLETED,
                updater.new_agent_message([text_part(self._lines.not_shown_text)])
            )
            return
        if turn.fresh_surface:
            prompt += "\n\n" + FRESH_SURFACE

        logger.info(
            "execute start: task=%s context=%s prompt=%r", updater.task_id, updater.context_id, prompt
        )
        self._reset_failed_stream_dump()
        # One clock for the turn: the recorder's batches and the measurement's requests
        # offset from the same instant (a2uiverse task-17.3 decision 3).
        started = time.monotonic()
        self._recorder.start_turn(
            context_id=updater.context_id,
            task_id=updater.task_id,
            kind=kind,
            prompt=prompt,
            action=action,
            started=started,
            model=self._model,
            effort=self._effort,
        )
        # The turn's measurement, fed by the model callbacks on the agent (measurement.py)
        # and handed to the recorder's turn at the end (task-17.3 decision 6).
        measuring = TurnMeasurement(started)
        bound_measurement = bind_measurement(measuring)
        bound = bind_turn_line(turn.line)
        try:
            fresh_from = pressed if turn.fresh_surface else None
            await self._attempts(prompt, updater, turn, fresh_from, measuring)
        except AuthRequired as err:
            # A tool needed a scope the token lacks: the run ends here, asking for it, and
            # nothing follows. The hub sends the press again once it is granted, as a
            # fresh request (task-12.9 decision 6).
            logger.info("task %s needs more access: %s", updater.task_id, ", ".join(err.missing))
            await updater.update_status(
                TaskState.TASK_STATE_AUTH_REQUIRED,
                auth_required_message(err, updater.context_id, updater.task_id)
            )
            self._recorder.end_turn(
                "auth-required", task_id=updater.task_id, requests=measuring.records()
            )
        except VendorSignInEnded as err:
            # The vendor no longer takes the account's token: the run fails, and the
            # account's sign-ins end so the client's next request asks the person to sign
            # in again (task-12.10 decision 7).
            logger.info("task %s: %s; the account's sign-ins end", updater.task_id, err)
            account = current_account()
            if account is not None and account.end_sign_ins is not None:
                await account.end_sign_ins()
            text = f"Your {self._app_name} sign-in has ended. Sign in again to continue."
            await updater.update_status(
                TaskState.TASK_STATE_FAILED,
                updater.new_agent_message([text_part(text)])
            )
            self._recorder.end_turn("failed", task_id=updater.task_id, requests=measuring.records())
        except asyncio.CancelledError:
            # tasks/cancel: once `cancel` has answered `canceled`, the SDK cancels this
            # run. The CancelledError lands on whatever the attempt was awaiting — the
            # model stream or an enqueue — and the attempt's finally closes the model
            # stream, and with it ADK's run; no further attempt starts. An MCP call
            # already sent is abandoned: its server finishes it and the reply goes
            # nowhere (task-8.9 decision 2).
            logger.info("task %s canceled", updater.task_id)
            self._recorder.end_turn("canceled", task_id=updater.task_id, requests=measuring.records())
            raise
        finally:
            unbind_turn_line(bound)
            unbind_measurement(bound_measurement)

    async def _attempts(
        self,
        prompt: str,
        updater: TaskUpdater,
        turn: Turn,
        fresh_from: str | None = None,
        measuring: TurnMeasurement | None = None,
    ) -> None:
        """One turn's model attempts, until a surface lands or the attempts run out.

        `fresh_from` is the surface an action came from, when the turn must leave it be.
        `measuring` is the turn's measurement, told which attempt each request belongs to.
        """
        if measuring is None:
            measuring = TurnMeasurement(time.monotonic())
        # What the renderer holds of the turn, across its attempts: the stream of each attempt
        # starts afresh, and the filter sends only what is new to the renderer, so a retry
        # patches the surface attempt 1 created in place (a2uiverse task-16.2 decision 3).
        stream_filter = _StreamFilter(self._fill_data)
        # Every line's catalog, the turn's first: a surface the model writes in another line's
        # id streams all the same, the kit painting it in the turn's own (`paint_in`).
        catalogs = [turn.context.get_catalog()] + [
            self._lines.context(line).get_catalog()
            for line in self._lines.lines()
            if line is not turn.line
        ]

        # One parser for the turn, which holds no state; each attempt reads through a stream
        # of its own, checked against an empty renderer state. So a retry may create again a
        # surface attempt 1 created, and an update to a surface an earlier turn painted is
        # refused with the rest of its block: the filter holds those back anyway, the kit
        # judges the whole response at the end of the attempt, and the filter's `flush`
        # sends what the stream did not.
        parser = DirectJsonParser(catalogs, progressive_keys=DEFAULT_PROGRESSIVE_KEYS)
        correction: str | None = None
        model_unavailable = False
        # Request-level paint metas (surfaceId -> meta), fed by the per-attempt tag
        # filter: a retry's re-declared tag overwrites, so the marker validation always
        # judges the latest declaration.
        paint_metas: dict[str, dict] = {}
        for attempt in range(1, self._max_attempts + 1):
            # A block the stream refuses is skipped, and the stream reads on past it.
            response_stream = parser.open_stream(after_rejected_block="continue")
            # Fresh per attempt: a partial tag a failed attempt left buffered must not
            # bleed into the next attempt's prose.
            tag_filter = PaintTitleTagFilter()
            accumulated = ""
            stream_error: Exception | None = None
            logger.info("attempt %d: calling model", attempt)
            measuring.begin_attempt(attempt)
            stream = self._responder.stream(
                prompt, correction, context_id=updater.context_id
            )
            try:
                async for token in stream:
                    accumulated += token
                    if response_stream is None:
                        continue
                    try:
                        stream_parts = response_stream.feed(token)
                    except (ValueError, TypeError) as err:
                        # Anything the stream raises ends it; the kit judges the attempt
                        # at its end and sends it then.
                        logger.debug("attempt %d: the response stream ended: %s", attempt, err)
                        response_stream = None
                        continue
                    stream_error = await self._send_stream_parts(
                        stream_parts,
                        updater,
                        stream_filter,
                        tag_filter,
                        paint_metas,
                        turn.catalog_id,
                        attempt=attempt,
                    )
                    if stream_error is not None:
                        break
                if stream_error is None and response_stream is not None:
                    # The text the stream still held as a possible tag, and the verdict on
                    # a block the response never closed.
                    try:
                        stream_parts = response_stream.close()
                    except (ValueError, TypeError) as err:
                        logger.debug("attempt %d: the response stream ended: %s", attempt, err)
                    else:
                        stream_error = await self._send_stream_parts(
                            stream_parts,
                            updater,
                            stream_filter,
                            tag_filter,
                            paint_metas,
                            turn.catalog_id,
                            attempt=attempt,
                        )
            except ModelTurnError as err:  # the turn errored out with zero output
                logger.warning("attempt %d model turn failed: %s", attempt, err)
                if "MALFORMED_FUNCTION_CALL" in err.error_code:
                    # A model mistake, not an outage: retry with a correction that
                    # names it — an unchanged retry fails identically, and the
                    # generic "failed validation" correction describes a response
                    # that never existed.
                    model_unavailable = False
                    correction = MALFORMED_CALL_CORRECTION
                else:
                    model_unavailable = True
                continue
            except (AuthRequired, VendorSignInEnded):
                raise  # not a failure of the attempt: the run ends here
            except Exception as err:  # model/infra failure (quota, 5xx, network)
                # Must not abort the SSE stream raw — the client would see a bare
                # network error. Retry with the prompt unchanged; a transient
                # provider error is not a correction-worthy model mistake.
                #
                # exc_info because anything reaching here is by definition unclassified:
                # the message alone cannot say which frame raised, and the attempt is
                # about to discard the evidence.
                logger.warning(
                    "attempt %d model stream failed: %s", attempt, err, exc_info=True
                )
                self._dump_failed_stream(accumulated, attempt, err)
                model_unavailable = True
                # No teardown between attempts: the retry patches the partial in place.
                continue
            finally:
                # Close the stream in-task: a mid-stream parser error breaks out with
                # the generator suspended, and left to GC finalization the ADK run
                # unwinds in a foreign context (late cancellation, otel detach noise).
                # A no-op when the stream was consumed to the end.
                with contextlib.suppress(Exception):
                    await stream.aclose()
            model_unavailable = False

            # Release prose the tag filter held back (a '<' that never became a tag);
            # skipped on a parser error — that attempt's tail is about to be retried.
            held = tag_filter.flush()
            if stream_error is None and held.strip():
                held_parts = [text_part(held)]
                self._recorder.record_batch(held_parts, task_id=updater.task_id)
                await updater.update_status(
                    TaskState.TASK_STATE_WORKING,
                    updater.new_agent_message(held_parts),
                )

            payload = paint_in(_collect_payload(parser, accumulated), turn.catalog_id)
            if self._fill_data is not None:
                payload = [self._fill_data(message) for message in payload]
            if not payload and stream_error is None and tag_filter.no_surface:
                # A declared prose-only turn (<no-surface/>): the explanation has
                # already streamed as prose, and nothing is painted — the renderer
                # holds its current view. Only the declaration makes this valid; an
                # undeclared surfaceless response still fails below and retries. A
                # response carrying both the marker and a surface takes the normal
                # surface path (the marker is simply stripped from the prose).
                logger.info(
                    "attempt %d: declared no-surface turn, task %s completed",
                    attempt,
                    updater.task_id,
                )
                self._recorder.end_turn(
                    "completed", task_id=updater.task_id, requests=measuring.records()
                )
                await updater.update_status(TaskState.TASK_STATE_COMPLETED)
                return
            try:
                # A block that is not JSON leaves nothing for the kit's checks to read: the
                # parser's verdict is the correction.
                if stream_error is not None:
                    raise stream_error
                if not payload:
                    raise ValueError("no A2UI surface found in the model response")
                _require_allowed_messages(payload)
                if fresh_from is not None:
                    _require_fresh_surface(payload, fresh_from)
                # Not every valid turn paints a new surface: an update to a live one
                # — a detail view opened in place, a bound list reordered — carries no
                # createSurface, and validate_surface requires one by definition. Judging
                # every turn as a whole surface forced the model to re-create a live
                # surface to pass validation, which tears down everything bound to it on
                # the renderer (task-4.6).
                if any(isinstance(m, dict) and "createSurface" in m for m in payload):
                    turn.context.validate_surface(payload)
                else:
                    turn.context.validate_update(payload)
                turn.line.question_policy(payload, paint_metas)
            except (ValueError, TypeError) as err:
                logger.warning(
                    "attempt %d produced an invalid surface: %s", attempt, err
                )
                # The verdict alone cannot explain a failure that repeats: only the
                # response itself shows what the model actually emitted, and it is
                # about to be discarded with the attempt.
                logger.warning(
                    "attempt %d raw model response (%d chars):\n%s",
                    attempt,
                    len(accumulated),
                    accumulated,
                )
                self._dump_failed_stream(accumulated, attempt, err)
                correction = (
                    "Your previous A2UI response failed validation with this error:\n"
                    f"{err}\nReturn a corrected, complete A2UI surface."
                )
                # No teardown between attempts: the retry patches the partial in place.
                continue

            self._dump_surface(payload)
            self._surfaces.record(updater.context_id, payload)
            # What the renderer still lacks of the validated payload goes now: an update or a
            # delete to a surface painted in an earlier turn, whole, and what the stream did
            # not reach of the turn's own surfaces.
            if unsent := stream_filter.flush(payload):
                unsent_parts = [stamped_part(m) for m in unsent]
                self._recorder.record_batch(unsent_parts, task_id=updater.task_id)
                await updater.update_status(
                    TaskState.TASK_STATE_WORKING,
                    updater.new_agent_message(unsent_parts),
                )
            logger.info("attempt %d: surface valid, task %s completed", attempt, updater.task_id)
            self._recorder.end_turn(
                "completed", task_id=updater.task_id, requests=measuring.records()
            )
            await updater.update_status(TaskState.TASK_STATE_COMPLETED)
            return

        # Attempts exhausted -> clean up the half-baked surface (so the renderer is not
        # left with broken partial UI), then apologize, matched to the last failure kind.
        await self._teardown(updater, stream_filter.created)
        apology = UNAVAILABLE_TEXT if model_unavailable else APOLOGY_TEXT
        apology_parts = [text_part(apology)]
        self._recorder.record_batch(apology_parts, task_id=updater.task_id)
        self._recorder.end_turn(
            "unavailable" if model_unavailable else "apology",
            task_id=updater.task_id,
            requests=measuring.records(),
        )
        await updater.update_status(
            TaskState.TASK_STATE_COMPLETED,
            updater.new_agent_message(apology_parts)
        )

    async def _teardown(self, updater: TaskUpdater, surface_ids: set[str]) -> None:
        """Deletes surfaces a failed attempt created, so the renderer is not left with
        a half-streamed zombie surface (and a retry can re-create the same id)."""
        if not surface_ids:
            return
        parts = [
            stamped_part({"deleteSurface": {"surfaceId": sid}})
            for sid in sorted(surface_ids)
        ]
        self._recorder.record_batch(parts, task_id=updater.task_id)
        await updater.update_status(
            TaskState.TASK_STATE_WORKING,
            updater.new_agent_message(parts),
        )

    async def _send_stream_parts(
        self,
        stream_parts: list[StreamPart],
        updater: TaskUpdater,
        stream_filter: _StreamFilter,
        tag_filter: PaintTitleTagFilter,
        paint_metas: dict[str, dict],
        catalog_id: str | None,
        *,
        attempt: int,
    ) -> A2uiParseError | None:
        """Sends what the response stream made ready, and returns the verdict on a block that
        cannot be read, where the attempt stops.

        A block that is not JSON, or that the response never closed, is the same failure class
        as an invalid surface, so it feeds the same correction/retry loop instead of escaping
        as a server error. A block the stream refuses for any other reason is the kit's to
        judge, at the end of the attempt and in its own words.
        """
        for response_part in stream_parts:
            if isinstance(response_part, ErrorPart):
                if isinstance(response_part.error, A2uiParseError):
                    return response_part.error
                logger.debug(
                    "attempt %d: the stream refused a block: %s", attempt, response_part.error
                )
                continue
            parts = self._parts_for(
                response_part,
                stream_filter,
                tag_filter,
                paint_metas,
                catalog_id,
            )
            if parts:
                self._recorder.record_batch(parts, task_id=updater.task_id)
                await updater.update_status(
                    TaskState.TASK_STATE_WORKING,
                    updater.new_agent_message(parts),
                )
        return None

    @staticmethod
    def _parts_for(
        response_part,
        stream_filter: _StreamFilter,
        tag_filter: PaintTitleTagFilter | None = None,
        paint_metas: dict[str, dict] | None = None,
        catalog_id: str | None = None,
    ) -> list[Part]:
        parts: list[Part] = []
        if isinstance(response_part, A2uiPart):
            messages = [
                admitted
                for message in to_message_dicts(response_part.a2ui)
                if (admitted := stream_filter.admit(message)) is not None
            ]
            # Every surface the turn creates is in the turn's catalog id, whatever id the
            # model copied out of an earlier turn in another line.
            if catalog_id is not None:
                messages = paint_in(messages, catalog_id)
            for msg in messages:
                parts.append(stamped_part(msg))
            return parts
        if response_part.text:
            text = response_part.text
            if tag_filter is not None:
                # Strip <paint-title> tags out of the prose; each completed tag becomes
                # a paintMeta shell part, emitted ahead of the createSurface it names
                # (the tag precedes the surface's <a2ui-json> block in the stream).
                text, metas = tag_filter.feed(text)
                for meta in metas:
                    if paint_metas is not None:
                        paint_metas[meta["surfaceId"]] = meta
                    parts.append(create_paint_meta_part(meta))
            if text:
                parts.append(text_part(text))
        return parts

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        # A bare `canceled` (task-8.9 decision 3). The SDK then cancels the running
        # execute(), which stops the model (see there).
        await TaskUpdater(event_queue, context.task_id, context.context_id).cancel()
