"""The A2UI version the kit speaks, v1.0, and the parts, card entry and press it reads and writes.

Every request is answered in v1.0, whatever it names: no version is chosen and no extension
header is read (a2uiverse task-21.16 decision 2). The stamp on every A2UI message the agent
sends says it.

The kit writes its own A2UI part, the card's A2UI entry and its reading of a press in place of
`a2ui-a2a`, which requires `a2a-sdk` below 0.4.0, to the same mapping (a2uiverse task-20.9
decisions 1 and 4).
"""

from __future__ import annotations

from collections.abc import Sequence

from a2a.types import AgentExtension, Message, Part
from a2ui.core.schema import ProtocolVersion
from google.protobuf import struct_pb2

from a2ui_agent_kit.wire import data_part, part_data

# The version the kit speaks, as a message's stamp and a catalog document write it.
A2UI_VERSION = ProtocolVersion.V1_0.value

# The A2UI extension's URI for v1.0, as upstream's extension specification writes it.
A2UI_EXTENSION_URI = "https://a2ui.org/a2a-extension/a2ui/v1.0"
A2UI_EXTENSION_DESCRIPTION = "Provides agent driven UI using the A2UI JSON format."
SUPPORTED_CATALOG_IDS_KEY = "supportedCatalogIds"

# An A2UI part's mark (a2uiverse task-21.10 decision 4).
A2UI_MIME_TYPE = "application/a2ui+json"

# The messages a model is shown and allowed; v1.0's others, `callRendererFunction` and
# `agentFunctionResponse`, are additions the kit takes none of (a2uiverse task-21.16 decision 5).
ALLOWED_MESSAGES = ("createSurface", "updateComponents", "updateDataModel", "deleteSurface")


def a2ui_extension(catalog_ids: Sequence[str]) -> AgentExtension:
    """The card's A2UI entry, its params flat, naming the app's catalog ids and nothing else
    (a2uiverse task-21.10 decision 5)."""
    extension = AgentExtension(uri=A2UI_EXTENSION_URI, description=A2UI_EXTENSION_DESCRIPTION)
    if catalog_ids:
        params = struct_pb2.Struct()
        params.update({SUPPORTED_CATALOG_IDS_KEY: list(catalog_ids)})
        extension.params.CopyFrom(params)
    return extension


def stamped(message: dict) -> dict:
    """`message` stamped `"1.0"`, the stamp written on a message that carries no version.

    Raises on a message stamped anything else, naming the stamp (a2uiverse task-21.16
    decision 10).
    """
    version = message.get("version")
    if version is None:
        return {"version": A2UI_VERSION, **message}
    if version != A2UI_VERSION:
        raise ValueError(
            f"an A2UI message is stamped {version!r}; the kit speaks A2UI {A2UI_VERSION} "
            f"alone, so a message is stamped {A2UI_VERSION!r} or carries no version"
        )
    return message


def stamped_part(message: dict) -> Part:
    """The A2A part one A2UI message goes out in, stamped `"1.0"`, marked
    `application/a2ui+json` in its metadata's `mimeType` and in its `media_type` (a2uiverse
    task-21.10 decision 4)."""
    return data_part(stamped(message), A2UI_MIME_TYPE)


def a2ui_messages(part: Part) -> list[dict]:
    """The A2UI messages a part holds by its content: one message object, or a bare list of
    them, each entry judged on its own. No mark is read, and a list wrapped as `{value: [...]}`
    is not read (a2uiverse task-20.9 decision 4)."""
    data = part_data(part)
    entries = data if isinstance(data, list) else [data]
    return [entry for entry in entries if isinstance(entry, dict) and "version" in entry]


def extract_action(message: Message | None) -> dict | None:
    """The A2UI action a message carries, when its stamp is `"1.0"`.

    A message stamped anything else is not an action, nor is a `rendererFunctionResponse`, a
    `callAgentFunction` or an `error`: each falls where a message with no action falls.
    """
    if message is None:
        return None
    for part in message.parts:
        for entry in a2ui_messages(part):
            action = entry.get("action")
            if entry.get("version") == A2UI_VERSION and isinstance(action, dict):
                return action
    return None
