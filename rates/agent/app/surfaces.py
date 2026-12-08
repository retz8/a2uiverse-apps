"""Florin's A2UI: the converter and the pair's rate over the last days, on one card.

The data model the tree binds to:

- `/amount`, the amount typed, a number;
- `/choice`, the pair the two selects show, `{from, to}`, written as a currency is chosen;
- `/quote`, the pair the result is computed for, `{base, quote, rate, date}`, written only when
  the agent answers, so while a newly chosen pair is fetched the result keeps the earlier one;
- `/currencies`, the selects' options, `{value, label}` for each currency;
- `/rows`, the pair's rate on each of the last days, newest first, `{date, rate}`.

The result is computed in the renderer, `convertAmount` over `/amount` and `/quote/rate`.
"""

from __future__ import annotations

from a2ui_agent_kit.versions import A2UI_VERSION

from app.frankfurter import Rate

CHOOSE = "choose-currency"
SWAP = "swap-currencies"

DAYS = 7


def _msg(op: str, payload: dict) -> dict:
    return {"version": A2UI_VERSION, op: payload}


def options(currencies: list[dict]) -> list[dict]:
    """The selects' options: each currency by its code, labelled with its code and name."""
    return [
        {"value": currency["code"], "label": f"{currency['code']} · {currency['name']}"}
        for currency in currencies
    ]


def quote(latest: Rate) -> dict:
    return {"base": latest.base, "quote": latest.quote, "rate": latest.rate, "date": latest.date}


def rows(series: list[Rate]) -> list[dict]:
    """The pair's rate on each day, newest first, the rate written as Frankfurter gives it."""
    return [{"date": rate.date, "rate": f"{rate.rate:g}"} for rate in reversed(series)]


def tree() -> list[dict]:
    choice = {"from": {"@path": "/choice/from"}, "to": {"@path": "/choice/to"}}
    return [
        {
            "id": "root",
            "component": "Card",
            "title": {"@call": "formatString", "args": {"value": "${/quote/base} to ${/quote/quote}"}},
            "children": ["converter", "result", "rate", "divider", "history_title", "history", "credit"],
        },
        {
            "id": "converter",
            "component": "Stack",
            "children": ["amount", "pair"],
        },
        {
            "id": "amount",
            "component": "NumberField",
            "label": {"@call": "formatString", "args": {"value": "Amount in ${/quote/base}"}},
            "value": {"@path": "/amount"},
        },
        {
            "id": "pair",
            "component": "Stack",
            "direction": "horizontal",
            "align": "end",
            "children": ["from", "swap", "to"],
        },
        {
            "id": "from",
            "component": "Select",
            "label": "From",
            "value": {"@path": "/choice/from"},
            "options": {"@path": "/currencies"},
            "action": {"event": {"name": CHOOSE, "context": choice}},
        },
        {
            "id": "swap",
            "component": "Button",
            "label": "Swap",
            "variant": "outline",
            "action": {
                "event": {
                    "name": SWAP,
                    "context": {"from": {"@path": "/quote/base"}, "to": {"@path": "/quote/quote"}},
                }
            },
        },
        {
            "id": "to",
            "component": "Select",
            "label": "To",
            "value": {"@path": "/choice/to"},
            "options": {"@path": "/currencies"},
            "action": {"event": {"name": CHOOSE, "context": choice}},
        },
        {
            "id": "result",
            "component": "Text",
            "variant": "figure",
            "text": {
                "@call": "formatCurrency",
                "args": {
                    "value": {
                        "@call": "convertAmount",
                        "args": {"amount": {"@path": "/amount"}, "rate": {"@path": "/quote/rate"}},
                    },
                    "currency": {"@path": "/quote/quote"},
                },
            },
        },
        {
            "id": "rate",
            "component": "Text",
            "variant": "caption",
            "text": {
                "@call": "formatString",
                "args": {
                    "value": "1 ${/quote/base} = ${/quote/rate} ${/quote/quote} on "
                    "${formatDate(value:${/quote/date}, format:'d MMM yyyy')}"
                },
            },
        },
        {"id": "divider", "component": "Separator"},
        {"id": "history_title", "component": "Text", "variant": "title", "text": "Last 7 days"},
        {
            "id": "history",
            "component": "List",
            "children": {"path": "/rows", "componentId": "day"},
        },
        {
            "id": "day",
            "component": "Item",
            "label": {"@call": "formatDate", "args": {"value": {"@path": "date"}, "format": "E d MMM"}},
            "value": {"@path": "rate"},
        },
        {"id": "credit", "component": "Text", "variant": "caption", "text": "Rates from Frankfurter"},
    ]


def paint(
    surface_id: str,
    catalog_id: str,
    *,
    amount: float,
    latest: Rate,
    series: list[Rate],
    currencies: list[dict],
) -> list[dict]:
    """A new converter on a surface of its own, its title the pair."""
    return [
        {"paintMeta": {"surfaceId": surface_id, "title": f"{latest.base} to {latest.quote}"}},
        _msg("createSurface", {"surfaceId": surface_id, "catalogId": catalog_id, "sendDataModel": True}),
        _msg(
            "updateDataModel",
            {
                "surfaceId": surface_id,
                "path": "/",
                "value": {
                    "amount": amount,
                    "choice": {"from": latest.base, "to": latest.quote},
                    "quote": quote(latest),
                    "currencies": options(currencies),
                    "rows": rows(series),
                },
            },
        ),
        _msg("updateComponents", {"surfaceId": surface_id, "components": tree()}),
    ]


def show_pair(surface_id: str, latest: Rate, series: list[Rate]) -> list[dict]:
    """The answer to a press: the new pair's rate and its days, written in place; the amount
    typed stays as it is."""
    return [
        _msg(
            "updateDataModel",
            {
                "surfaceId": surface_id,
                "path": "/choice",
                "value": {"from": latest.base, "to": latest.quote},
            },
        ),
        _msg("updateDataModel", {"surfaceId": surface_id, "path": "/quote", "value": quote(latest)}),
        _msg("updateDataModel", {"surfaceId": surface_id, "path": "/rows", "value": rows(series)}),
    ]
