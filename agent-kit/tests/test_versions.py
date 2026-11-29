"""A2UI v1.0 alone (a2uiverse task-21.16): the card's one entry, every request answered in v1.0
whatever it names, the stamp and the mark at send, the actions taken, the renderer's capabilities
and data model read, the version a catalog document declares, and the recorder.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import pytest
from a2a.types import Message, Part, Role
from google.protobuf.json_format import MessageToDict
from starlette.testclient import TestClient

from a2ui_agent_kit.catalog import catalog_context
from a2ui_agent_kit.catalog_lines import advertised_catalog_ids, catalog_lines
from a2ui_agent_kit.executor_deterministic import DeterministicAgentExecutor
from a2ui_agent_kit.executor_llm import APOLOGY_TEXT, MAX_ATTEMPTS, LlmAgentExecutor
from a2ui_agent_kit.paint_meta import PAINT_META_MIME
from a2ui_agent_kit.recorder import SessionRecorder
from a2ui_agent_kit.responses import fixture_responder
from a2ui_agent_kit.server import build_agent_card, build_app
from a2ui_agent_kit.versions import A2UI_MIME_TYPE, A2UI_VERSION, stamped_part
from a2ui_agent_kit.wire import data_part, part_data, part_text, plain, text_part

from .conftest import FIXTURES_DIR, make_config
from .test_catalog_lines import NEW_ID, OLD_ID, _old_line, _two_line_config
from .test_llm_executor import _BAD_SURFACE_S1, _FakeResponder, _valid_surface_text

V1_URI = "https://a2ui.org/a2a-extension/a2ui/v1.0"
BASE = "http://localhost:19999"
GRPC = "localhost:19998"

# The extension URIs a request may name; none of them changes the answer.
REQUESTS = {
    "v1.0": [V1_URI],
    "v0.9": ["https://a2ui.org/a2a-extension/a2ui/v0.9"],
    "v0.9.1": ["https://a2ui.org/a2a-extension/a2ui/v0.9.1"],
    "none": [],
}
# Stamps other than "1.0", each of which stops the kit at send and is not an action.
OTHER_STAMPS = ["v0.9", "v0.9.1", "v1.0", "1.1"]


def _responder_pair():
    return fixture_responder(
        FIXTURES_DIR / "deterministic",
        {"greet": "greeting.json", "open": "titled.json"},
        text_fixture="digest.json",
        surface_prefix="test",
    )


def _config(tmp_path: Path, **overrides):
    build_response, build_text_response = _responder_pair()
    fields = dict(build_response=build_response, build_text_response=build_text_response)
    fields.update(overrides)
    return make_config("basic", tmp_path, **fields)


class _Ctx:
    """A request as the A2A server hands it over: its message and the extensions it names."""

    def __init__(self, message: Message, requested: list[str] = ()):
        self.message = message
        self.current_task = None
        self.task_id = "t1"
        self.context_id = message.context_id or "c1"
        self.requested_extensions = set(requested)


class _Sent:
    """A data part as it went out, made plain."""

    def __init__(self, part: Part):
        self.data = part_data(part)
        self.metadata = plain(part.metadata)
        self.media_type = part.media_type


class _Queue:
    def __init__(self):
        self.events = []

    async def enqueue_event(self, event):
        self.events.append(event)

    def parts(self) -> list[Part]:
        found = []
        for event in self.events:
            status = getattr(event, "status", None)
            if status is not None and status.HasField("message"):
                found.extend(status.message.parts)
        return found

    def a2ui_parts(self) -> list[_Sent]:
        return [
            _Sent(p)
            for p in self.parts()
            if isinstance(part_data(p), dict) and "paintMeta" not in part_data(p)
        ]

    def texts(self) -> list[str]:
        return [text for p in self.parts() if (text := part_text(p)) is not None]


def _text(text: str = "What needs my attention today?", metadata=None) -> Message:
    return Message(
        message_id="m1",
        role=Role.ROLE_USER,
        parts=[text_part(text)],
        metadata=metadata,
        context_id="c1",
    )


def _data(data: dict) -> Message:
    return Message(message_id="m2", role=Role.ROLE_USER, parts=[data_part(data)], context_id="c1")


def _action(name: str, stamp: str | None = A2UI_VERSION) -> Message:
    message = {"action": {"name": name, "surfaceId": "s1"}}
    return _data(message if stamp is None else {"version": stamp, **message})


def _deterministic(config) -> DeterministicAgentExecutor:
    return DeterministicAgentExecutor(
        config.build_response, config.build_text_response, lines=catalog_lines(config)
    )


def _llm(config, responder, **kwargs) -> LlmAgentExecutor:
    return LlmAgentExecutor(responder, config, **kwargs)


def _model_text(text: str, version: str | None) -> str:
    """A model response with every message the model wrote stamped `version`, or none."""
    head, _, rest = text.partition("<a2ui-json>")
    body, _, tail = rest.partition("</a2ui-json>")
    messages = [{k: v for k, v in m.items() if k != "version"} for m in json.loads(body)]
    if version is not None:
        messages = [{"version": version, **m} for m in messages]
    return f"{head}<a2ui-json>{json.dumps(messages)}</a2ui-json>{tail}"


def _assert_stamped(parts: list[_Sent]) -> None:
    # Stamped "1.0" and marked application/a2ui+json in both fields (a2uiverse task-21.10
    # decision 4).
    assert parts
    for part in parts:
        assert part.data["version"] == "1.0"
        assert part.metadata == {"mimeType": "application/a2ui+json"}
        assert part.media_type == "application/a2ui+json"


# ---- the config and the card -------------------------------------------------------------


def test_the_config_has_no_version_setting(tmp_path):
    with pytest.raises(TypeError, match="a2ui_versions"):
        make_config("basic", tmp_path, a2ui_versions=["v0.9"])


def test_the_card_lists_one_v1_entry_its_params_flat(tmp_path):
    config = make_config("basic", tmp_path)
    card = build_agent_card(config, BASE, grpc_address=GRPC)

    assert [MessageToDict(e) for e in card.capabilities.extensions] == [
        {
            "uri": V1_URI,
            "description": "Provides agent driven UI using the A2UI JSON format.",
            "params": {"supportedCatalogIds": ["https://example.test/a2uiverse-kit/basic/catalog.json"]},
        }
    ]


def test_the_card_names_an_old_line_beside_the_current_one(tmp_path):
    card = build_agent_card(_two_line_config(tmp_path), BASE, grpc_address=GRPC)
    (entry,) = [MessageToDict(e) for e in card.capabilities.extensions]
    assert entry["params"] == {"supportedCatalogIds": [NEW_ID, OLD_ID]}


# ---- every request answered in v1.0 ------------------------------------------------------


# A request as each JSON-RPC wire writes it: A2A 1.0's, and A2A 0.3's through the Python A2A
# SDK's own 0.3 layer. Each names the extensions in its own header.
WIRES = {
    "1.0": {
        "send": "SendMessage",
        "stream": "SendStreamingMessage",
        "header": "A2A-Extensions",
        "message": {
            "messageId": "m1",
            "role": "ROLE_USER",
            "parts": [{"text": "What needs my attention today?"}],
        },
    },
    "0.3": {
        "send": "message/send",
        "stream": "message/stream",
        "header": "X-A2A-Extensions",
        "message": {
            "kind": "message",
            "messageId": "m1",
            "role": "user",
            "parts": [{"kind": "text", "text": "What needs my attention today?"}],
        },
    },
}


def _send(client: TestClient, wire: str, method: str, requested: list[str]):
    spoken = WIRES[wire]
    headers = {"A2A-Version": wire}
    if requested:
        headers[spoken["header"]] = ", ".join(requested)
    rpc = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": spoken[method],
        "params": {"message": spoken["message"]},
    }
    return client.post("/", json=rpc, headers=headers)


def _status_message_parts(result: dict) -> list[dict]:
    """The parts of the status message an answer or a stream event carries, on either wire."""
    status = (result.get("task") or result.get("statusUpdate") or result).get("status") or {}
    return (status.get("message") or {}).get("parts", [])


def _stamps(parts: list[dict]) -> set[str]:
    return {
        p["data"]["version"]
        for p in parts
        if isinstance(p.get("data"), dict) and "version" in p["data"]
    }


@pytest.mark.parametrize("wire", WIRES)
@pytest.mark.parametrize("request_name", REQUESTS)
def test_a_served_request_is_answered_in_v1_whatever_it_names(tmp_path, wire, request_name):
    app = build_app(_config(tmp_path), "deterministic", "localhost", 19999)
    with TestClient(app) as client:
        response = _send(client, wire, "send", REQUESTS[request_name])

    assert "A2A-Extensions" not in response.headers
    assert "X-A2A-Extensions" not in response.headers
    assert _stamps(_status_message_parts(response.json()["result"])) == {"1.0"}


@pytest.mark.parametrize("wire", WIRES)
@pytest.mark.parametrize("request_name", REQUESTS)
def test_a_streamed_request_is_answered_in_v1(tmp_path, wire, request_name):
    app = build_app(_config(tmp_path), "deterministic", "localhost", 19999)
    with TestClient(app) as client:
        response = _send(client, wire, "stream", REQUESTS[request_name])

    events = [json.loads(line[5:]) for line in response.text.splitlines() if line.startswith("data:")]
    stamps = set().union(*(_stamps(_status_message_parts(e["result"])) for e in events))
    assert stamps == {"1.0"}


@pytest.mark.parametrize("request_name", REQUESTS)
async def test_the_model_path_is_answered_in_v1(tmp_path, request_name):
    queue = _Queue()
    await _llm(_config(tmp_path), _FakeResponder([_valid_surface_text()])).execute(
        _Ctx(_text(), REQUESTS[request_name]), queue
    )
    _assert_stamped(queue.a2ui_parts())


# ---- the stamp ---------------------------------------------------------------------------


def test_the_stamp_writes_1_0_on_a_message_that_carries_no_version():
    message = {"deleteSurface": {"surfaceId": "s"}}
    part = stamped_part(message)
    assert part_data(part) == {"version": "1.0", "deleteSurface": {"surfaceId": "s"}}
    assert plain(part.metadata) == {"mimeType": A2UI_MIME_TYPE}
    assert part.media_type == A2UI_MIME_TYPE
    assert message == {"deleteSurface": {"surfaceId": "s"}}


def test_the_stamp_keeps_a_message_stamped_1_0():
    message = {"version": "1.0", "deleteSurface": {"surfaceId": "s"}}
    assert part_data(stamped_part(message)) == message


@pytest.mark.parametrize("stamp", OTHER_STAMPS)
def test_the_stamp_raises_on_any_other_version_naming_it(stamp):
    with pytest.raises(ValueError, match=f"stamped '{stamp}'"):
        stamped_part({"version": stamp, "deleteSurface": {"surfaceId": "s"}})


async def test_a_fixture_written_in_v1_goes_out_stamped_and_marked(tmp_path):
    queue = _Queue()
    await _deterministic(_config(tmp_path)).execute(_Ctx(_text()), queue)
    _assert_stamped(queue.a2ui_parts())


async def test_a_fixture_stamped_anything_else_stops_in_the_kit(tmp_path):
    stale = tmp_path / "stale.json"
    stale.write_text(
        json.dumps([{"version": "v0.9", "deleteSurface": {"surfaceId": "placeholder"}}]),
        encoding="utf-8",
    )
    build_response, build_text_response = fixture_responder(
        tmp_path, {}, text_fixture="stale.json", surface_prefix="test"
    )
    config = make_config(
        "basic", tmp_path, build_response=build_response, build_text_response=build_text_response
    )
    with pytest.raises(ValueError, match="stamped 'v0.9'"):
        await _deterministic(config).execute(_Ctx(_text()), _Queue())


async def test_a_paint_meta_part_is_left_as_it_is(tmp_path):
    queue = _Queue()
    await _deterministic(_config(tmp_path)).execute(_Ctx(_action("open")), queue)

    metas = [_Sent(p) for p in queue.parts() if "paintMeta" in (part_data(p) or {})]
    assert [(m.data, m.metadata, m.media_type) for m in metas] == [
        (
            {"paintMeta": {"surfaceId": "test-1", "title": "Digest"}},
            {"mimeType": PAINT_META_MIME},
            PAINT_META_MIME,
        )
    ]
    _assert_stamped(queue.a2ui_parts())


async def test_the_unhandled_event_fallback_goes_out_stamped_1_0(tmp_path):
    queue = _Queue()
    await _deterministic(_config(tmp_path)).execute(_Ctx(_action("mystery")), queue)

    (part,) = queue.a2ui_parts()
    assert part.data["updateComponents"]["components"][0]["text"] == "Unhandled event: mystery"
    _assert_stamped([part])


async def test_the_models_streamed_parts_go_out_stamped_1_0(tmp_path):
    responder = _FakeResponder([_model_text(_valid_surface_text(), "1.0")])
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_text()), queue)
    assert responder.calls == 1
    assert any("createSurface" in p.data for p in queue.a2ui_parts())
    _assert_stamped(queue.a2ui_parts())


async def test_a_model_writing_another_version_is_corrected(tmp_path):
    responder = _FakeResponder(
        [_model_text(_valid_surface_text(), "v0.9"), _valid_surface_text()]
    )
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_text()), queue)

    assert responder.calls == 2
    assert "'v0.9'" in responder.corrections[1]
    _assert_stamped(queue.a2ui_parts())


async def test_the_end_of_turn_flush_goes_out_stamped_1_0(tmp_path):
    # An update to a surface an earlier turn painted is held back and sent at the turn's end.
    update = [
        {
            "version": "1.0",
            "updateComponents": {
                "surfaceId": "proposal",
                "components": [
                    {"id": "root", "component": "Card", "child": "said"},
                    {"id": "said", "component": "Text", "text": "Discarded"},
                ],
            },
        }
    ]
    responder = _FakeResponder(["<a2ui-json>" + json.dumps(update) + "</a2ui-json>"])
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_text("discard it")), queue)
    (part,) = queue.a2ui_parts()
    assert part.data["updateComponents"]["surfaceId"] == "proposal"
    _assert_stamped([part])


async def test_the_teardown_delete_goes_out_stamped_1_0(tmp_path):
    responder = _FakeResponder([_BAD_SURFACE_S1] * MAX_ATTEMPTS)
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_text()), queue)
    deletes = [p for p in queue.a2ui_parts() if "deleteSurface" in p.data]
    assert [p.data for p in deletes] == [{"version": "1.0", "deleteSurface": {"surfaceId": "s1"}}]
    _assert_stamped(queue.a2ui_parts())
    assert APOLOGY_TEXT in queue.texts()


# ---- the four messages -------------------------------------------------------------------


async def test_a_payload_carrying_another_message_is_corrected(tmp_path):
    call = {
        "version": "1.0",
        "callRendererFunction": {
            "functionCallId": "f1",
            "surfaceId": "s1",
            "callFunction": {"@call": "required", "args": {"value": "x"}},
        },
    }
    head, _, rest = _valid_surface_text().partition("<a2ui-json>")
    body, _, tail = rest.partition("</a2ui-json>")
    with_call = f"{head}<a2ui-json>{json.dumps([*json.loads(body), call])}</a2ui-json>{tail}"
    responder = _FakeResponder([with_call, _valid_surface_text()])
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_text()), queue)

    assert responder.calls == 2
    assert "callRendererFunction" in responder.corrections[1]
    assert "createSurface, updateComponents, updateDataModel and deleteSurface" in (
        responder.corrections[1]
    )
    assert not any("callRendererFunction" in p.data for p in queue.a2ui_parts())


# ---- the actions -------------------------------------------------------------------------


async def test_deterministic_takes_an_action_stamped_1_0(tmp_path):
    queue = _Queue()
    await _deterministic(_config(tmp_path)).execute(_Ctx(_action("greet")), queue)
    (part,) = queue.a2ui_parts()
    assert part.data["updateComponents"]["components"][0]["text"] == "ok"


# A message carrying no action the kit takes: one stamped another version or none, and the
# other renderer-to-agent messages, each falling where a message with no action falls.
NOT_ACTIONS = {
    **{f"stamped {stamp}": {"version": stamp, "action": {"name": "greet", "surfaceId": "s1"}} for stamp in OTHER_STAMPS},
    "unstamped": {"action": {"name": "greet", "surfaceId": "s1"}},
    "rendererFunctionResponse": {
        "version": "1.0",
        "rendererFunctionResponse": {"functionCallId": "f1", "value": True},
    },
    "callAgentFunction": {
        "version": "1.0",
        "callAgentFunction": {"functionCallId": "f1", "callFunction": {"@call": "lookup", "args": {}}},
    },
    "error": {
        "version": "1.0",
        "error": {"code": "VALIDATION_FAILED", "surfaceId": "s1", "message": "bad"},
    },
}


@pytest.mark.parametrize("name", NOT_ACTIONS)
async def test_deterministic_takes_nothing_but_an_action_stamped_1_0(tmp_path, name):
    queue = _Queue()
    await _deterministic(_config(tmp_path)).execute(_Ctx(_data(NOT_ACTIONS[name])), queue)
    (part,) = queue.a2ui_parts()
    # The message carries nothing the executor reads: the unhandled-event paint.
    assert part.data["updateComponents"]["components"][0]["text"] == "Unhandled event: "


async def test_the_model_path_takes_an_action_stamped_1_0(tmp_path):
    responder = _FakeResponder([_valid_surface_text()])
    await _llm(_config(tmp_path), responder).execute(_Ctx(_action("greet")), _Queue())
    assert responder.calls == 1
    assert 'activated the "greet" action' in responder.prompts[0]


@pytest.mark.parametrize("name", NOT_ACTIONS)
async def test_the_model_path_takes_nothing_but_an_action_stamped_1_0(tmp_path, name):
    responder = _FakeResponder([_valid_surface_text()])
    queue = _Queue()
    await _llm(_config(tmp_path), responder).execute(_Ctx(_data(NOT_ACTIONS[name])), queue)
    # Nothing to compose: the apology, no model call.
    assert responder.calls == 0
    assert queue.texts() == [APOLOGY_TEXT]


# ---- the renderer's capabilities ---------------------------------------------------------


def _capabilities(value) -> Message:
    return _text(metadata={"a2uiRendererCapabilities": value})


def test_the_ids_are_read_under_1_0():
    message = _capabilities({"1.0": {"supportedCatalogIds": [OLD_ID, NEW_ID]}})
    assert advertised_catalog_ids(message) == [OLD_ID, NEW_ID]


@pytest.mark.parametrize(
    "metadata",
    [
        None,
        {},
        # The capabilities of v0.9, under their old key: not read.
        {"a2uiClientCapabilities": {"v0.9": {"supportedCatalogIds": [OLD_ID]}}},
        {"a2uiClientCapabilities": {"supportedCatalogIds": [OLD_ID]}},
        # No "1.0" entry: none sent.
        {"a2uiRendererCapabilities": {"v0.9": {"supportedCatalogIds": [OLD_ID]}}},
    ],
)
def test_a_request_carrying_no_1_0_capabilities_sends_none(metadata):
    assert advertised_catalog_ids(_text(metadata=metadata)) is None


MALFORMED = {
    "not an object": "everything",
    "entry not an object": {"1.0": ["x"]},
    "ids not a list": {"1.0": {"supportedCatalogIds": "x"}},
    "ids missing": {"1.0": {}},
    # Finding 43: a key the v1.0 renderer_capabilities.json leaves open, refused by the reader.
    "a key beside the two": {"1.0": {"supportedCatalogIds": [OLD_ID], "other": True}},
}


@pytest.mark.parametrize("name", MALFORMED)
def test_capabilities_the_reader_refuses_are_read_as_none_sent_with_a_warning(name, caplog):
    with caplog.at_level(logging.WARNING, logger="a2ui_agent_kit.catalog_lines"):
        assert advertised_catalog_ids(_capabilities(MALFORMED[name])) is None
    (record,) = caplog.records
    assert record.getMessage().startswith("the renderer's capabilities are read as none sent: ")


@pytest.mark.parametrize(
    ("capabilities", "painted_in"),
    [
        ({"1.0": {"supportedCatalogIds": [OLD_ID]}}, OLD_ID),
        ({"1.0": {"supportedCatalogIds": [NEW_ID, OLD_ID]}}, NEW_ID),
        # Malformed: painted in the app's current catalog, as for none sent.
        ({"1.0": {"supportedCatalogIds": [OLD_ID], "other": True}}, NEW_ID),
    ],
)
async def test_a_turn_is_painted_in_the_line_the_capabilities_name(
    tmp_path, capabilities, painted_in
):
    queue = _Queue()
    await _deterministic(_two_line_config(tmp_path)).execute(
        _Ctx(_capabilities(capabilities)), queue
    )
    (create,) = [p.data["createSurface"] for p in queue.a2ui_parts() if "createSurface" in p.data]
    assert create["catalogId"] == painted_in


# ---- the renderer's data model -----------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "read"), [("a2uiRendererDataModel", True), ("a2uiClientDataModel", False)]
)
async def test_the_data_model_is_read_from_a2ui_renderer_data_model_alone(tmp_path, key, read):
    surfaces = {"s1": {"selected": ["pr-7"]}}
    responder = _FakeResponder([_valid_surface_text()])
    message = _text(metadata={key: {"version": "1.0", "surfaces": surfaces}})
    await _llm(_config(tmp_path), responder).execute(_Ctx(message), _Queue())
    assert ('"pr-7"' in responder.prompts[0]) is read


# ---- the catalog document's version ------------------------------------------------------


def _catalog_declaring(tmp_path: Path, version: str | None, name: str = "catalog.json") -> Path:
    document = json.loads((FIXTURES_DIR / "catalog-basic.json").read_text(encoding="utf-8"))
    document.pop("protocolVersion")
    if version is not None:
        document["protocolVersion"] = version
    path = tmp_path / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.mark.parametrize("version", ["0.9", "0.9.1"])
def test_a_current_line_declaring_another_version_stops_the_app(tmp_path, version):
    path = _catalog_declaring(tmp_path, version)
    config = make_config("basic", tmp_path, catalog_path=path)
    with pytest.raises(ValueError, match=f"{re.escape(str(path))} declares protocolVersion '{version}'"):
        build_app(config, "deterministic", "localhost", 19999)


def test_a_version_the_sdk_does_not_know_stops_the_app_in_its_words(tmp_path):
    path = _catalog_declaring(tmp_path, "1.1")
    config = make_config("basic", tmp_path, catalog_path=path)
    with pytest.raises(Exception, match=f"{re.escape(str(path))}.*'1.1'"):
        build_app(config, "deterministic", "localhost", 19999)


def test_an_old_line_declaring_another_version_stops_the_app(tmp_path):
    document = json.loads((FIXTURES_DIR / "catalog-custom.json").read_text(encoding="utf-8"))
    document["protocolVersion"] = "0.9"
    old = tmp_path / "old-catalog.json"
    old.write_text(json.dumps(document), encoding="utf-8")
    config = _two_line_config(
        tmp_path, old_catalog_line=_old_line(tmp_path, catalog_path=old)
    )
    with pytest.raises(ValueError, match=f"{re.escape(str(old))} declares protocolVersion '0.9'"):
        build_app(config, "deterministic", "localhost", 19999)


def test_a_document_declaring_no_version_is_refused_in_the_sdks_words(tmp_path):
    path = _catalog_declaring(tmp_path, None)
    config = make_config("basic", tmp_path, catalog_path=path)
    with pytest.raises(Exception, match="declares no 'protocolVersion'"):
        catalog_context(config).get_catalog()


def test_a_document_declaring_1_0_loads_at_1_0(tmp_path):
    config = make_config("basic", tmp_path)
    assert catalog_context(config).get_catalog().protocol_version == "1.0"


# ---- the recorder ------------------------------------------------------------------------


def test_the_recorder_keeps_a_1_0_part_as_it_was_sent_and_no_other_stamp(tmp_path):
    recorder = SessionRecorder(tmp_path)
    recorder.start_turn(context_id="ctx", task_id="t", kind="utterance", prompt="p")
    sent = {"version": "1.0", "createSurface": {"surfaceId": "s1", "catalogId": "c"}}
    foreign = {"version": "v0.9", "createSurface": {"surfaceId": "s2", "catalogId": "c"}}
    recorder.record_batch([stamped_part(sent), data_part(foreign)], task_id="t")
    recorder.end_turn("completed", task_id="t")

    session = json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))
    (batch,) = session["turns"][0]["batches"]
    assert batch["messages"] == [sent]
