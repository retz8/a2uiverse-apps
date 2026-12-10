"""Gazetteer's tools for the two model modes: the same two over Wikipedia or its snapshot.

`live` reads English Wikipedia; `stub` reads the snapshot kept in the repository. `find_city`
answers a city, or the one sentence to reply with when there is none to show; `places_to_see`
answers places already written as the surface's rows, so every value the model puts on the
screen is Wikipedia's as the tool gave it.
"""

from __future__ import annotations

from app import surfaces
from app.wikipedia import Ambiguous, Live, NoPlaces, NotFound, Snapshot, WikipediaError, snapshot

ASK_CITY = "Which city would you like places to see in?"
UNREACHED = "Wikipedia couldn't be reached. Please try again in a moment."


def ambiguous(name: str) -> str:
    return f"Wikipedia has several places called {name}. Which one do you mean?"


def not_found(name: str) -> str:
    return f"Gazetteer couldn't find {name} on Wikipedia."


def no_places(title: str) -> str:
    return f"Wikipedia doesn't list places to see in {title}."


def _tools(source: Live | Snapshot) -> list:
    def find_city(name: str) -> dict:
        """Finds a city, a town or a region on English Wikipedia by its name.

        Args:
            name: The place as the person names it, such as "Kyoto" or "Lisboa".

        Returns:
            An object with the city's `title`, its one-line `description`, its `page`, its
            `latitude` and `longitude` and its tourist-attractions `category`; or a `reply`, the
            one sentence to answer with when there is no city to show.
        """
        if not name.strip():
            return {"reply": ASK_CITY}
        try:
            city = source.city(name)
        except Ambiguous as error:
            return {"reply": ambiguous(str(error))}
        except NotFound:
            return {"reply": not_found(name)}
        except NoPlaces as error:
            return {"reply": no_places(str(error))}
        except WikipediaError:
            return {"reply": UNREACHED}
        return {
            "title": city.title,
            "description": city.description,
            "page": city.page,
            "latitude": city.latitude,
            "longitude": city.longitude,
            "category": city.category,
        }

    def places_to_see(category: str, latitude: float, longitude: float, offset: int = 0) -> dict:
        """Lists the places to see near a city and inside its category, in Wikipedia's order.

        Args:
            category: The city's tourist-attractions category, as find_city gave it.
            latitude: The city's latitude, as find_city gave it.
            longitude: The city's longitude, as find_city gave it.
            offset: Where in Wikipedia's order the places start: 0 for the first, else the
                `next` of the previous answer.

        Returns:
            An object with `places`, each written as the surface's row: `name`, `description`,
            `page`, `photo`, `credit` and `source`; `next`, the offset of the places that
            follow, -1 when none follow; and `more`, the label of the button that asks for
            them, empty when none follow. Or a `reply`, the one sentence to answer with.
        """
        try:
            answer = source.places(category, float(latitude), float(longitude), int(offset))
        except WikipediaError:
            return {"reply": UNREACHED}
        return {
            "places": [surfaces.row(place) for place in answer.places],
            "next": surfaces.NO_MORE if answer.next is None else answer.next,
            "more": surfaces.MORE_LABEL if answer.next is not None else "",
        }

    return [find_city, places_to_see]


STUB_TOOLS = _tools(snapshot())
LIVE_TOOLS = _tools(Live())
