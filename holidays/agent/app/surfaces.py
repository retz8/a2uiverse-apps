"""Redletter's A2UI: a country's public holidays on the days asked about, the year behind them.

The data model the tree binds to:

- `/choice`, the country code the select shows, written as a country is chosen;
- `/countries`, the select's options, `{value, label}` for each country;
- `/period`, `{start, end, label}`: the days asked about as ISO dates and the heading that names
  them; `start` and `end` are empty when the question named no days and the rows are the
  country's next holidays;
- `/days`, the rows, `{date, name, note}`, the note empty or the regions a holiday holds in;
- `/none`, the line for days that hold no holiday, else empty;
- `/year`, `{year, count, days}`: the year the days start in, how many public holidays it holds,
  and its rows, which the disclosure opens with no request.

A country chosen is the one press, answered in place with the new country's rows for the same
days.
"""

from __future__ import annotations

from datetime import date

from a2ui_agent_kit.versions import A2UI_VERSION

from app.nager import Holiday

CHOOSE = "choose-country"

NEXT_LABEL = "Next holidays"

REGIONS_NOTE = "In some regions only"

NO_HOLIDAY = "No public holidays in these days."

_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _msg(op: str, payload: dict) -> dict:
    return {"version": A2UI_VERSION, op: payload}


def options(countries: list[dict]) -> list[dict]:
    """The select's options: each country by its code, labelled with its name."""
    return [{"value": country["code"], "label": country["name"]} for country in countries]


def note(holiday: Holiday) -> str:
    """The quiet second line of a holiday that holds in some regions, else empty."""
    return f"{REGIONS_NOTE}: {', '.join(holiday.regions)}" if holiday.regions else ""


def rows(days: list[Holiday]) -> list[dict]:
    return [{"date": day.date, "name": day.name, "note": note(day)} for day in days]


def period_label(start: str, end: str) -> str:
    """The days as a heading: "29 April to 5 May 2027", "1 to 7 May 2027", "28 December 2027 to
    3 January 2028", "1 May 2027"; the next holidays when no days are named."""
    if not start or not end:
        return NEXT_LABEL
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    tail = f"{last.day} {_MONTHS[last.month - 1]} {last.year}"
    if first == last:
        return tail
    if first.year != last.year:
        return f"{first.day} {_MONTHS[first.month - 1]} {first.year} to {tail}"
    if first.month != last.month:
        return f"{first.day} {_MONTHS[first.month - 1]} to {tail}"
    return f"{first.day} to {tail}"


def day_label(day: str) -> str:
    """A day in words: "Mon 17 May 2027"."""
    when = date.fromisoformat(day)
    return f"{_WEEKDAYS[when.weekday()]} {when.day} {_MONTHS[when.month - 1]} {when.year}"


def none_line(next_holiday: Holiday | None) -> str:
    """The line for days that hold no holiday, naming the next one when there is one."""
    if next_holiday is None:
        return NO_HOLIDAY
    return f"{NO_HOLIDAY} The next is {next_holiday.name}, on {day_label(next_holiday.date)}."


def year_of(start: str, days: list[Holiday]) -> int:
    """The year the disclosure counts: the year the days start in, else the year of the first of
    the next holidays."""
    if start:
        return date.fromisoformat(start).year
    return date.fromisoformat(days[0].date).year


def model(
    *,
    country: str,
    countries: list[dict],
    start: str,
    end: str,
    days: list[Holiday],
    next_holiday: Holiday | None,
    year: int,
    year_days: list[Holiday],
) -> dict:
    return {
        "choice": country,
        "countries": options(countries),
        "period": {"start": start, "end": end, "label": period_label(start, end)},
        "days": rows(days),
        "none": "" if days else none_line(next_holiday),
        "year": {"year": year, "count": len(year_days), "days": rows(year_days)},
    }


def _item(component_id: str) -> dict:
    """A holiday's row: its weekday and date as the mark, its name, its regions' line."""
    return {
        "id": component_id,
        "component": "Item",
        "mark": {"@call": "formatDate", "args": {"value": {"@path": "date"}, "format": "E d MMM"}},
        "title": {"@path": "name"},
        "note": {"@path": "note"},
    }


def tree() -> list[dict]:
    return [
        {
            "id": "root",
            "component": "Stack",
            "children": ["heading", "days", "none", "year"],
        },
        {
            "id": "heading",
            "component": "Stack",
            "direction": "horizontal",
            "align": "end",
            "children": ["country", "period"],
        },
        {
            "id": "country",
            "component": "Select",
            "label": "Country",
            "value": {"@path": "/choice"},
            "options": {"@path": "/countries"},
            "action": {
                "event": {
                    "name": CHOOSE,
                    "context": {
                        "country": {"@path": "/choice"},
                        "start": {"@path": "/period/start"},
                        "end": {"@path": "/period/end"},
                    },
                }
            },
        },
        {"id": "period", "component": "Text", "variant": "heading", "text": {"@path": "/period/label"}},
        {"id": "days", "component": "List", "children": {"path": "/days", "componentId": "day"}},
        _item("day"),
        {"id": "none", "component": "Text", "text": {"@path": "/none"}},
        {
            "id": "year",
            "component": "Disclosure",
            "summary": {
                "@call": "formatString",
                "args": {"value": "${/year/count} public holidays in ${/year/year}"},
            },
            "children": ["year_days"],
        },
        {
            "id": "year_days",
            "component": "List",
            "children": {"path": "/year/days", "componentId": "year_day"},
        },
        _item("year_day"),
    ]


def paint(surface_id: str, catalog_id: str, data: dict, country_name: str) -> list[dict]:
    """A new screen on a surface of its own, its title the country and the days."""
    title = f"{country_name}, {data['period']['label']}"
    return [
        {"paintMeta": {"surfaceId": surface_id, "title": title}},
        _msg("createSurface", {"surfaceId": surface_id, "catalogId": catalog_id, "sendDataModel": True}),
        _msg("updateDataModel", {"surfaceId": surface_id, "path": "/", "value": data}),
        _msg("updateComponents", {"surfaceId": surface_id, "components": tree()}),
    ]


def show_country(surface_id: str, data: dict) -> list[dict]:
    """The answer to a country chosen: its rows for the same days, written in place."""
    return [
        _msg("updateDataModel", {"surfaceId": surface_id, "path": f"/{key}", "value": data[key]})
        for key in ("choice", "days", "none", "year")
    ]
