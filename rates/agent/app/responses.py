"""Deterministic mode: a question or a press to A2UI, computed from the snapshot.

No model and no fixture files: every answer is built from the snapshot of Frankfurter's answers
(`app/frankfurter.py`), as `live` builds its answers from Frankfurter itself. The text path does
not route: any question opens a converter on the default pair, as the kit's own responder answers
any question with its canned surface. A currency chosen and the swap are answered in place, with
the new pair's rate and its days.
"""

from __future__ import annotations

from itertools import count

from a2ui_agent_kit.responses import fallback

from app import surfaces
from app.catalog_id import CATALOG_ID
from app.frankfurter import FrankfurterError, snapshot, week_ending

# The pair and the amount a question opens on.
DEFAULT_FROM = "USD"
DEFAULT_TO = "EUR"
DEFAULT_AMOUNT = 100

# The action names Florin's surfaces fire. Anything else falls through to the kit's visible
# "unhandled" response rather than a silent no-op.
ACTIONS = (surfaces.CHOOSE, surfaces.SWAP)

_surfaces = count(1)


def _pair(base: str, quote: str):
    data = snapshot()
    latest = data.latest(base, quote)
    start, end = week_ending(latest.date, surfaces.DAYS)
    return latest, data.series(base, quote, start, end)


def build_text_response(text: str) -> list[dict]:
    latest, series = _pair(DEFAULT_FROM, DEFAULT_TO)
    return surfaces.paint(
        f"rates-{next(_surfaces)}",
        CATALOG_ID,
        amount=DEFAULT_AMOUNT,
        latest=latest,
        series=series,
        currencies=snapshot().currencies(),
    )


def build_response(action: dict) -> list[dict]:
    name = action.get("name", "")
    context = action.get("context") or {}
    surface_id = action.get("surfaceId", "")
    if name not in ACTIONS:
        return fallback(name, surface_id)
    base, quote = str(context.get("from", "")), str(context.get("to", ""))
    if name == surfaces.SWAP:
        base, quote = quote, base
    try:
        latest, series = _pair(base, quote)
    except FrankfurterError as error:
        return fallback(f"{name} ({error})", surface_id)
    return surfaces.show_pair(surface_id, latest, series)
