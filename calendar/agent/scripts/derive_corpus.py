"""Derives the stub and deterministic corpora from a recorded live run.

Task-2.6 decision 11: one live run, three consumers. The captured MCP payloads become the
stub backend's fixtures; the recorded painted streams become the deterministic agent's
fixtures. Neither is hand-authored — that is what keeps the canned data real-shaped.

Nothing is pseudonymized on the way through, because nothing needs to be: the run reads the
test account's seeded primary calendar, whose contents are authored (task-2.7 decision 4). The payload SHAPES
are the API's own, which is the half of phase decision 1 that teaches the model what fields
exist; the values are the seed's.

    uv run python -m scripts.seed_calendar --account <test account email>
    A2UI_RECORD_DIR=.recordings uv run python -m app --mode live --host localhost
    uv run python scripts/record_beats.py --beats 1,2,3,4 --model <model>
    uv run python scripts/derive_corpus.py --account <test account email>

Everything this writes is tracked and therefore published, so `tests/test_corpus_is_publishable.py`
runs over the result. Do not commit a corpus that fails it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from a2ui_agent_kit.corpus import settled_messages

AGENT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AGENT))


def _self_email() -> str:
    """The test account's own address — its primary calendar's id, which Google flags `self`
    on every seeded event — named with `--account`.

    It is not personal data, but it is an identifier, and it is the only string in a capture
    that the authored seed did not put there.
    """
    if "--account" in sys.argv:
        return sys.argv[sys.argv.index("--account") + 1]
    return ""


SELF_EMAIL = _self_email()

from app.tool_shaping import mask_injected_addresses  # noqa: E402

CAPTURED = AGENT / ".recordings" / "payloads"
BEATS = AGENT / "recordings" / "beats"
STUB = AGENT / "app" / "fixtures" / "stub"
DETERMINISTIC = AGENT / "app" / "fixtures" / "deterministic"


def richest(path: Path, key: str) -> dict | None:
    """The captured payload carrying the most of `key` — the most useful one to replay."""
    best = None
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        if not isinstance(doc, dict) or key not in doc:
            continue
        if best is None or len(doc.get(key) or []) > len(best.get(key) or []):
            best = doc
    return best


def write(path: Path, payload: object, note: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"{path.name:22} <- {note}")

def strip_links(value: object) -> object:
    """Neutralises `htmlLink`, which carries the calendar id base64-encoded in its `eid`.

    Not an address, so `mask` does not see it and the publishability guard does not either —
    but it is still an identifier bound for a public repo, and nothing on a surface uses it.
    """
    if isinstance(value, dict):
        return {
            k: ("https://example.com/event" if k == "htmlLink" else strip_links(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [strip_links(v) for v in value]
    return value


def clean(value: object) -> object:
    return strip_links(mask_injected_addresses(value, SELF_EMAIL))


def derive_stub() -> None:
    events = richest(CAPTURED / "list_events.jsonl", "events")
    if events:
        events = clean(events)
        write(STUB / "list-events.json", events, f"{len(events['events'])} events")

    event_file = CAPTURED / "get_event.jsonl"
    if event_file.is_file():
        by_id: dict[str, dict] = {}
        for line in event_file.read_text(encoding="utf-8").splitlines():
            try:
                doc = json.loads(line)
            except ValueError:
                continue
            if isinstance(doc, dict) and doc.get("id"):
                by_id[doc["id"]] = clean(doc)
        if by_id:
            write(STUB / "get-event.json", by_id, f"{len(by_id)} events")

    calendars = richest(CAPTURED / "list_calendars.jsonl", "calendars")
    if calendars:
        write(STUB / "list-calendars.json", clean(calendars), "calendar list")

    freebusy = richest(CAPTURED / "query_freebusy.jsonl", "busy")
    if freebusy:
        write(STUB / "query-freebusy.json", clean(freebusy), f"{len(freebusy['busy'])} busy")


# The zone the recorded times are in: the test account's calendar, whose seed writes times
# local to it, answered in UTC. A canned answer cannot follow the person's zone, so it names its own.
RECORDED_ZONE = "UTC"
_TIME = re.compile(r"\d{1,2}:\d{2}")


def named_zone(value: object, zone: str = RECORDED_ZONE) -> object:
    """`value` with every `when` that shows a time ending in the zone it is in."""
    if isinstance(value, list):
        return [named_zone(each, zone) for each in value]
    if not isinstance(value, dict):
        return value
    named = {key: named_zone(each, zone) for key, each in value.items()}
    when = named.get("when")
    if isinstance(when, str) and _TIME.search(when) and not when.endswith(f" {zone}"):
        named["when"] = f"{when} {zone}"
    return named


def derive_deterministic() -> None:
    # All or nothing: a partial corpus is worse than none, because the tests that depend on
    # it key on the directory existing and would run against a half-set.
    if not BEATS.is_dir() or not any(BEATS.glob("beat-*.json")):
        print("no beats recorded — skipping the deterministic corpus")
        return

    digest = BEATS / "beat-1-agenda-digest.json"
    if digest.is_file():
        messages = settled_messages(digest)
        if messages:
            write(DETERMINISTIC / "agenda-digest.json", named_zone(messages), f"{len(messages)} messages")

    # A drill-down is a new screen, as the live agent paints it, so it keeps its createSurface
    # and the kit answers it on a fresh surface; every other action response is a partial
    # update against a surface the client already holds, so it carries no createSurface.
    for beat, name in (
        ("beat-2-event-detail.json", "open-event.json"),
        ("beat-3-event-create.json", "confirm-event.json"),
        ("beat-4-rsvp-toggle.json", "rsvp-toggle.json"),
    ):
        path = BEATS / beat
        if not path.is_file():
            continue
        messages = [
            m
            for m in settled_messages(path)
            if (name == "open-event.json" or "createSurface" not in m)
            # The confirm replays the question's paint as its answer: the answer is no question.
            and not (name == "confirm-event.json" and "paintMeta" in m)
        ]
        if messages:
            write(DETERMINISTIC / name, named_zone(messages), f"{len(messages)} messages")

    # Declining a proposal paints nothing new; the canned response says so on the live surface.
    write(
        DETERMINISTIC / "cancel-event.json",
        [
            {
                "version": "1.0",
                "updateComponents": {
                    "components": [
                        {"id": "root", "component": "SurfaceContainer", "child": "declined", "container": "low"},
                        {"id": "declined", "component": "Text", "text": "Proposal discarded"},
                    ]
                },
            }
        ],
        "authored (a decline paints no new data)",
    )


if __name__ == "__main__":
    # --beats-only: a repaint recorded against the stub has no fresh MCP payloads, so only
    # the deterministic corpus is derived and the stub's fixtures stay as they are.
    if "--beats-only" not in sys.argv:
        if not CAPTURED.is_dir():
            raise SystemExit(
                f"no captured payloads at {CAPTURED}. Record a run first — see agent/README.md."
            )
        derive_stub()
    derive_deterministic()
    print("\nNow run: uv run pytest tests/test_corpus_is_publishable.py")
