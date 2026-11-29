from pathlib import Path

import pytest

from a2ui_agent_kit.catalog import catalog_context
from a2ui_agent_kit.versions import A2UI_VERSION

from app.config import CONFIG
from app.responses import _EVENT_FIXTURES
from tests.helpers import run_executor

validate_payload = catalog_context(CONFIG).validate_payload

# Every in-process answer is stamped "1.0", the one A2UI version the kit speaks.


# The canned corpus is derived from a live recording run; these skip until one exists.
requires_corpus = pytest.mark.skipif(
    not (
        Path(__file__).resolve().parents[1]
        / "app"
        / "fixtures"
        / "deterministic"
        / "agenda-digest.json"
    ).is_file(),
    reason="deterministic corpus not recorded yet (see agent/README.md)",
)


@requires_corpus
@pytest.mark.parametrize("event", sorted(_EVENT_FIXTURES))
async def test_emitted_event_payload_conforms_to_catalog(event):
    payload = await run_executor({"name": event, "surfaceId": "test", "context": {}})
    validate_payload(payload)  # must not raise
    assert {message["version"] for message in payload} == {A2UI_VERSION}


async def test_emitted_unknown_event_fallback_conforms_to_catalog():
    payload = await run_executor({"name": "nope", "surfaceId": "s2", "context": {}})
    validate_payload(payload)  # must not raise
    assert {message["version"] for message in payload} == {A2UI_VERSION}


def test_validator_rejects_non_conformant_component():
    bad = [
        {
            "version": A2UI_VERSION,
            "updateComponents": {
                "surfaceId": "s1",
                "components": [{"id": "x", "component": "NotARealComponent", "text": "y"}],
            },
        }
    ]
    with pytest.raises(ValueError):
        validate_payload(bad)


@requires_corpus
async def test_emitted_text_prompt_payload_conforms_to_catalog():
    from tests.helpers import run_executor_text

    payload = await run_executor_text("hello agent")
    validate_payload(payload)  # must not raise
    assert {message["version"] for message in payload} == {A2UI_VERSION}
