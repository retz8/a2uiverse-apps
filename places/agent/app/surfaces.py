"""Gazetteer's A2UI: a city's places to see, as rows of a guidebook's index.

The data model the tree binds to:

- `/city`, `{title, description}`: the city's page title and Wikipedia's one-line description of
  it;
- `/search`, `{category, latitude, longitude, next}`: what the next places are searched by, and
  the search's offset for them, `-1` when none follow;
- `/places`, the rows, each `{name, description, page, photo, credit, source}`: the page's title,
  its one-line description and its address, and its free photo's address, its credit line and
  its page on Commons, these three empty for a place with no free photo;
- `/more`, the label of the button that asks for the next places, empty when none follow.

"More places" is the one press, answered in place: each new place written at its own index of
`/places`, then `/search/next` and `/more`.
"""

from __future__ import annotations

from a2ui_agent_kit.versions import A2UI_VERSION

from app.wikipedia import City, Place, Places

MORE = "more-places"

MORE_LABEL = "More places"

WIKIPEDIA_LINE = "Text from Wikipedia, under CC BY-SA 4.0"
WIKIPEDIA_LICENCE = "https://creativecommons.org/licenses/by-sa/4.0/"

# `/search/next` when no places follow.
NO_MORE = -1


def _msg(op: str, payload: dict) -> dict:
    return {"version": A2UI_VERSION, op: payload}


def credit(place: Place) -> str:
    """A photo's credit line, naming its author and its licence: "Photo: Jordy Meow, CC BY-SA
    3.0"; for a file whose author Commons does not give, "Photo on Wikimedia Commons, CC BY-SA
    3.0"."""
    if not place.photo:
        return ""
    if place.author:
        return ", ".join(part for part in (f"Photo: {place.author}", place.licence) if part)
    return ", ".join(part for part in ("Photo on Wikimedia Commons", place.licence) if part)


def row(place: Place) -> dict:
    return {
        "name": place.name,
        "description": place.description,
        "page": place.page,
        "photo": place.photo,
        "credit": credit(place),
        "source": place.source if place.photo else "",
    }


def model(city: City, answer: Places) -> dict:
    return {
        "city": {"title": city.title, "description": city.description},
        "search": {
            "category": city.category,
            "latitude": city.latitude,
            "longitude": city.longitude,
            "next": NO_MORE if answer.next is None else answer.next,
        },
        "places": [row(place) for place in answer.places],
        "more": MORE_LABEL if answer.next is not None else "",
    }


def tree() -> list[dict]:
    return [
        {
            "id": "root",
            "component": "Stack",
            "gap": "large",
            "children": ["city", "places", "more", "wikipedia"],
        },
        {"id": "city", "component": "Stack", "gap": "small", "children": ["title", "about"]},
        {"id": "title", "component": "Text", "variant": "heading", "text": {"@path": "/city/title"}},
        {
            "id": "about",
            "component": "Text",
            "variant": "quiet",
            "text": {"@path": "/city/description"},
        },
        {"id": "places", "component": "List", "children": {"path": "/places", "componentId": "place"}},
        {
            "id": "place",
            "component": "Stack",
            "direction": "horizontal",
            "align": "start",
            "children": ["photo", "body"],
        },
        # The photo's description is empty: the name beside it says what it shows, and the name is
        # the one component on the row bound to it, where navigation to a place lands.
        {"id": "photo", "component": "Image", "url": {"@path": "photo"}, "description": ""},
        {
            "id": "body",
            "component": "Stack",
            "gap": "small",
            "children": ["name", "description", "credit"],
        },
        {
            "id": "name",
            "component": "Link",
            "variant": "name",
            "text": {"@path": "name"},
            "url": {"@path": "page"},
        },
        {"id": "description", "component": "Text", "text": {"@path": "description"}},
        {
            "id": "credit",
            "component": "Link",
            "variant": "quiet",
            "text": {"@path": "credit"},
            "url": {"@path": "source"},
        },
        {
            "id": "more",
            "component": "Button",
            "label": {"@path": "/more"},
            "action": {
                "event": {
                    "name": MORE,
                    "context": {
                        "category": {"@path": "/search/category"},
                        "latitude": {"@path": "/search/latitude"},
                        "longitude": {"@path": "/search/longitude"},
                        "offset": {"@path": "/search/next"},
                    },
                }
            },
        },
        {
            "id": "wikipedia",
            "component": "Link",
            "variant": "quiet",
            "text": WIKIPEDIA_LINE,
            "url": WIKIPEDIA_LICENCE,
        },
    ]


def title(city: City) -> str:
    return f"Places to see in {city.title}"


def paint(surface_id: str, catalog_id: str, city: City, answer: Places) -> list[dict]:
    """A new screen on a surface of its own, its title naming the city. The data model is written
    one path at a time, each message holding one of its four parts."""
    data = model(city, answer)
    return [
        {"paintMeta": {"surfaceId": surface_id, "title": title(city)}},
        _msg("createSurface", {"surfaceId": surface_id, "catalogId": catalog_id, "sendDataModel": True}),
        *(
            _msg("updateDataModel", {"surfaceId": surface_id, "path": f"/{key}", "value": value})
            for key, value in data.items()
        ),
        _msg("updateComponents", {"surfaceId": surface_id, "components": tree()}),
    ]


def more_places(surface_id: str, offset: int, answer: Places) -> list[dict]:
    """The answer to "More places": each new place at its own index, then what follows them."""
    rows = [
        _msg(
            "updateDataModel",
            {"surfaceId": surface_id, "path": f"/places/{offset + index}", "value": row(place)},
        )
        for index, place in enumerate(answer.places)
    ]
    following = NO_MORE if answer.next is None else answer.next
    return [
        *rows,
        _msg("updateDataModel", {"surfaceId": surface_id, "path": "/search/next", "value": following}),
        _msg(
            "updateDataModel",
            {
                "surfaceId": surface_id,
                "path": "/more",
                "value": MORE_LABEL if answer.next is not None else "",
            },
        ),
    ]
