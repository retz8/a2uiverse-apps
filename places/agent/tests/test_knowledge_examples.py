"""Conformance gate for the curated example surfaces in `app/knowledge/examples/`.

Each example file is a named-field envelope `{name, intent, messages}` whose `messages` is an
A2UI message sequence in the exact wire format the live agent must emit. One creates a surface
and is checked whole with `validate_surface`; the other is the answer to a press, an update-only
turn with no createSurface, and is checked for conformance with `validate_payload`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from a2ui_agent_kit.catalog import catalog_context

from app.config import CONFIG

_context = catalog_context(CONFIG)
validate_surface = _context.validate_surface
validate_payload = _context.validate_payload

_EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "app" / "knowledge" / "examples"
_EXAMPLE_FILES = sorted(_EXAMPLES_DIR.glob("*.json"))


def test_there_is_at_least_one_example():
    assert _EXAMPLE_FILES, f"no example surfaces in {_EXAMPLES_DIR}"


@pytest.mark.parametrize("path", _EXAMPLE_FILES, ids=lambda p: p.stem)
def test_example_envelope_shape(path: Path):
    example = json.loads(path.read_text(encoding="utf-8"))
    assert set(example) >= {"name", "intent", "messages"}, (
        f"{path.name}: envelope must carry name, intent, messages"
    )
    assert isinstance(example["name"], str) and example["name"]
    assert isinstance(example["intent"], str) and example["intent"]
    assert isinstance(example["messages"], list) and example["messages"]


@pytest.mark.parametrize("path", _EXAMPLE_FILES, ids=lambda p: p.stem)
def test_example_messages_conform_to_catalog(path: Path):
    messages = json.loads(path.read_text(encoding="utf-8"))["messages"]
    creates = any("createSurface" in m for m in messages)
    (validate_surface if creates else validate_payload)(messages)  # must not raise
