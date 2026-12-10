"""Deterministic mode: a question or a press to A2UI, computed from the snapshot.

No model and no fixture files: every answer is built from the snapshot of Nager.Date's answers
(`app/nager.py`), as `live` builds its answers from Nager.Date itself. The text path does not
route: any question opens Japan's public holidays over Golden Week, as the kit's own responder
answers any question with its canned surface. A country chosen is answered in place, with that
country's rows for the same days.
"""

from __future__ import annotations

from itertools import count

from a2ui_agent_kit.responses import fallback

from app import surfaces
from app.catalog_id import CATALOG_ID
from app.nager import NagerError, Snapshot, in_period, next_after, snapshot

# The country and the days a question opens on.
DEFAULT_COUNTRY = "JP"
DEFAULT_START = "2027-04-29"
DEFAULT_END = "2027-05-05"

# The action names Redletter's surfaces fire. Anything else falls through to the kit's visible
# "unhandled" response rather than a silent no-op.
ACTIONS = (surfaces.CHOOSE,)

_surfaces = count(1)


def screen(source: Snapshot, country: str, start: str, end: str) -> dict:
    """The data model of one country's holidays: over the days named, else its next ones."""
    if start and end:
        days = in_period(source, country, start, end)
        next_holiday = None if days else next_after(source, country, end)
    else:
        days, next_holiday = source.next(country), None
    year = surfaces.year_of(start, days)
    return surfaces.model(
        country=country,
        countries=source.countries(),
        start=start,
        end=end,
        days=days,
        next_holiday=next_holiday,
        year=year,
        year_days=source.holidays(country, year),
    )


def _name(source: Snapshot, country: str) -> str:
    return next((c["name"] for c in source.countries() if c["code"] == country), country)


def build_text_response(text: str) -> list[dict]:
    data = snapshot()
    return surfaces.paint(
        f"holidays-{next(_surfaces)}",
        CATALOG_ID,
        screen(data, DEFAULT_COUNTRY, DEFAULT_START, DEFAULT_END),
        _name(data, DEFAULT_COUNTRY),
    )


def build_response(action: dict) -> list[dict]:
    name = action.get("name", "")
    context = action.get("context") or {}
    surface_id = action.get("surfaceId", "")
    if name not in ACTIONS:
        return fallback(name, surface_id)
    country = str(context.get("country", "")).upper()
    start, end = str(context.get("start") or ""), str(context.get("end") or "")
    try:
        data = screen(snapshot(), country, start, end)
    except NagerError as error:
        return fallback(f"{name} ({error})", surface_id)
    return surfaces.show_country(surface_id, data)
