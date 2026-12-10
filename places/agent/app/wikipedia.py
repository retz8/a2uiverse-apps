"""English Wikipedia's Action API, read live or from the snapshot kept in the repository.

Gazetteer reads two things. A city: its page, found by its name through Wikipedia's redirects,
with its coordinates, its one-line description and its tourist-attractions category, a category
whose name starts "Tourist attractions in", found by a search of category titles. Its places:
Wikipedia's search near the city and inside that category, in the search's own order, each page
with its one-line description and its free photo, and each photo's author and licence on
Commons. `live` asks Wikipedia for each, one request after another, every one carrying
Gazetteer's User-Agent. `deterministic` and `stub` read the snapshot `scripts/take_snapshot.py`
took: Kyoto, Lisbon and Seoul, each with its first sixteen places.

Text from Wikipedia is kept as Wikipedia gives it. A photo's author comes from Commons as HTML
and is read as text.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

import httpx

from app.card import APP_NAME, VERSION

API = "https://en.wikipedia.org/w/api.php"

# Wikimedia's User-Agent policy: the client's name and version, a way to reach its operator, and
# the library it is built on.
USER_AGENT = (
    f"{APP_NAME}/{VERSION} (https://github.com/retz8/a2uiverse-apps) httpx/{httpx.__version__}"
)

SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshot"
SNAPSHOT_CITIES = ("Kyoto", "Lisbon", "Seoul")
SNAPSHOT_PLACES = 16

CATEGORY = "Tourist attractions in "

# How many places one answer holds, how far from the city the search reaches, and the width a
# photo is asked at, one of Wikimedia's standard thumbnail widths.
PAGE = 8
RADIUS = "10km"
PHOTO_WIDTH = 250

_TIMEOUT = httpx.Timeout(15.0)


class WikipediaError(RuntimeError):
    """Wikipedia refused the request or could not be reached."""


class Ambiguous(WikipediaError):
    """The name is a page of several places."""


class NotFound(WikipediaError):
    """Wikipedia has no page by the name."""


class NoPlaces(WikipediaError):
    """The page is not a place with a tourist-attractions category."""


@dataclass(frozen=True)
class City:
    title: str
    description: str
    page: str
    latitude: float
    longitude: float
    category: str


@dataclass(frozen=True)
class Place:
    name: str
    description: str
    page: str
    # The free photo's address at PHOTO_WIDTH, its author and licence, and its page on Commons;
    # each empty for a page with no free photo, the author also when Commons gives none.
    photo: str = ""
    author: str = ""
    licence: str = ""
    source: str = ""


@dataclass(frozen=True)
class Places:
    places: tuple[Place, ...]
    # The search's offset for the places that follow, or None when none follow.
    next: int | None


def _get(**params: object) -> dict:
    query = {"action": "query", "format": "json", "formatversion": "2", **params}
    try:
        response = httpx.get(
            API, params=query, headers={"User-Agent": USER_AGENT}, timeout=_TIMEOUT
        )
    except httpx.HTTPError as error:
        raise WikipediaError(f"Wikipedia could not be reached: {error}") from error
    if response.status_code != 200:
        raise WikipediaError(f"Wikipedia answered {response.status_code}")
    body = response.json()
    if "error" in body:
        raise WikipediaError(f"Wikipedia answered {body['error'].get('code')}: {body['error'].get('info')}")
    return body


def text_of(markup: str) -> str:
    """HTML read as text: its tags left out, its entities read, its spaces made one."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def base_name(title: str) -> str:
    """A title's name: "Nara, Nara" and "Nara (city)" are "Nara"."""
    return re.split(r"[,(]", title, maxsplit=1)[0].strip()


def choose_category(title: str, found: list[str]) -> str | None:
    """The city's tourist-attractions category among the ones a search of titles found: the one
    named for the title, then the one named for its city, then the first whose name holds the
    title's first word."""
    name = base_name(title)
    for wanted in (f"{CATEGORY}{title}", f"{CATEGORY}{name} (city)"):
        if wanted in found:
            return wanted
    first = name.split()[0].lower() if name else ""
    return next((each for each in found if first and first in each.lower()), None)


@dataclass(frozen=True)
class _Credit:
    author: str
    licence: str
    source: str


class Live:
    """English Wikipedia itself."""

    def city(self, name: str) -> City:
        body = _get(
            titles=name,
            redirects=1,
            prop="coordinates|description|pageprops|info",
            ppprop="disambiguation",
            inprop="url",
        )
        pages = body.get("query", {}).get("pages") or []
        page = pages[0] if pages else {}
        if not page or page.get("missing") or page.get("invalid"):
            raise NotFound(name)
        title = page["title"]
        if "disambiguation" in (page.get("pageprops") or {}):
            raise Ambiguous(base_name(name) or title)
        coordinates = page.get("coordinates") or []
        category = self._category(title) if coordinates else None
        if not category:
            raise NoPlaces(title)
        return City(
            title=title,
            description=page.get("description", ""),
            page=page["fullurl"],
            latitude=coordinates[0]["lat"],
            longitude=coordinates[0]["lon"],
            category=category,
        )

    def _category(self, title: str) -> str | None:
        body = _get(
            list="search",
            srsearch=f'intitle:"{CATEGORY.strip()}" {base_name(title)}',
            srnamespace=14,
            srlimit=10,
            srprop="",
        )
        found = [
            hit["title"].removeprefix("Category:") for hit in body.get("query", {}).get("search", [])
        ]
        return choose_category(title, found)

    def places(self, category: str, latitude: float, longitude: float, offset: int = 0) -> Places:
        body = _get(
            generator="search",
            gsrsearch=f'nearcoord:{RADIUS},{latitude},{longitude} deepcat:"{category}"',
            gsrnamespace=0,
            gsrlimit=PAGE,
            gsroffset=offset,
            prop="description|pageimages|info",
            piprop="thumbnail|name",
            pithumbsize=PHOTO_WIDTH,
            pilicense="free",
            inprop="url",
        )
        pages = sorted(body.get("query", {}).get("pages", []), key=lambda page: page["index"])
        files = [page["pageimage"] for page in pages if page.get("thumbnail")]
        credits = self._credits(files) if files else {}
        places = []
        for page in pages:
            photo = (page.get("thumbnail") or {}).get("source", "")
            credit = credits.get(page.get("pageimage", "").replace(" ", "_")) if photo else None
            places.append(
                Place(
                    name=page["title"],
                    description=page.get("description", ""),
                    page=page["fullurl"],
                    photo=photo,
                    **(asdict(credit) if credit else {}),
                )
            )
        following = body.get("continue", {}).get("gsroffset")
        return Places(tuple(places), int(following) if following is not None else None)

    def _credits(self, files: list[str]) -> dict[str, _Credit]:
        """Each file's author, licence and page on Commons, by its name, spaces as underscores."""
        body = _get(
            titles="|".join(f"File:{name}" for name in files),
            prop="imageinfo",
            iiprop="extmetadata|url",
            iiextmetadatafilter="Artist|LicenseShortName",
        )
        credits = {}
        for page in body.get("query", {}).get("pages", []):
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            credits[page["title"].removeprefix("File:").replace(" ", "_")] = _Credit(
                author=text_of((meta.get("Artist") or {}).get("value", "")),
                licence=text_of((meta.get("LicenseShortName") or {}).get("value", "")),
                source=info.get("descriptionurl", ""),
            )
        return credits


class Snapshot:
    """The snapshot: Wikipedia's answers for three cities, as served on the day it was taken."""

    def __init__(self, directory: Path = SNAPSHOT_DIR) -> None:
        entries = json.loads((directory / "cities.json").read_text(encoding="utf-8"))
        self._cities = [
            (City(**{key: entry[key] for key in City.__dataclass_fields__}),
             tuple(Place(**place) for place in entry["places"]))
            for entry in entries
        ]

    @property
    def cities(self) -> list[City]:
        return [city for city, _ in self._cities]

    def city(self, name: str) -> City:
        wanted = name.strip().lower()
        for city, _ in self._cities:
            if wanted == city.title.lower():
                return city
        raise NotFound(name)

    def places(self, category: str, latitude: float, longitude: float, offset: int = 0) -> Places:
        for city, places in self._cities:
            if city.category == category:
                shown = places[offset : offset + PAGE]
                following = offset + PAGE if offset + PAGE < len(places) else None
                return Places(shown, following)
        raise WikipediaError(f"Wikipedia answered nothing for {category}")


@cache
def snapshot() -> Snapshot:
    return Snapshot()
