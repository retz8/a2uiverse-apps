"""Deterministic mode: a question or a press to A2UI, computed from the snapshot.

No model and no fixture files: every answer is built from the snapshot of Wikipedia's answers
(`app/wikipedia.py`), as `live` builds its answers from Wikipedia itself. The text path reads
only which of the snapshot's cities a question names, and opens on Kyoto when it names none of
them. "More places" is answered in place with the next places of the same search.
"""

from __future__ import annotations

from itertools import count

from a2ui_agent_kit.responses import fallback

from app import surfaces
from app.catalog_id import CATALOG_ID
from app.wikipedia import City, Snapshot, WikipediaError, snapshot

# The city a question naming none of the snapshot's opens on.
DEFAULT_CITY = "Kyoto"

# The action names Gazetteer's surfaces fire. Anything else falls through to the kit's visible
# "unhandled" response rather than a silent no-op.
ACTIONS = (surfaces.MORE,)

_surfaces = count(1)


def city_named(source: Snapshot, text: str) -> City:
    """The snapshot's city the question names, else the one a question opens on."""
    asked = text.lower()
    named = [city for city in source.cities if city.title.lower() in asked]
    return named[0] if named else source.city(DEFAULT_CITY)


def build_text_response(text: str) -> list[dict]:
    data = snapshot()
    city = city_named(data, text)
    answer = data.places(city.category, city.latitude, city.longitude)
    return surfaces.paint(f"places-{next(_surfaces)}", CATALOG_ID, city, answer)


def build_response(action: dict) -> list[dict]:
    name = action.get("name", "")
    context = action.get("context") or {}
    surface_id = action.get("surfaceId", "")
    if name not in ACTIONS:
        return fallback(name, surface_id)
    try:
        offset = int(context.get("offset", surfaces.NO_MORE))
        if offset < 0:
            raise WikipediaError("no more places follow")
        answer = snapshot().places(
            str(context.get("category", "")),
            float(context.get("latitude", 0)),
            float(context.get("longitude", 0)),
            offset,
        )
    except (WikipediaError, TypeError, ValueError) as error:
        return fallback(f"{name} ({error})", surface_id)
    return surfaces.more_places(surface_id, offset, answer)
