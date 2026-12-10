"""The tools of the two model modes: the snapshot for `stub`, Wikipedia for `live`."""

from __future__ import annotations

import httpx
import pytest

from app import wikipedia
from app.tools import LIVE_TOOLS, STUB_TOOLS
from app.wikipedia import choose_category, text_of

stub = {tool.__name__: tool for tool in STUB_TOOLS}
live = {tool.__name__: tool for tool in LIVE_TOOLS}

KYOTO = {
    "title": "Kyoto",
    "description": "City in the Kansai region of Japan",
    "page": "https://en.wikipedia.org/wiki/Kyoto",
    "latitude": 35.01161,
    "longitude": 135.76811,
    "category": "Tourist attractions in Kyoto",
}


def _kyoto(offset: int = 0) -> dict:
    return stub["places_to_see"](KYOTO["category"], KYOTO["latitude"], KYOTO["longitude"], offset)


def test_both_modes_hold_the_same_two_tools():
    assert [t.__name__ for t in STUB_TOOLS] == ["find_city", "places_to_see"]
    assert [t.__name__ for t in LIVE_TOOLS] == ["find_city", "places_to_see"]


def test_the_snapshot_finds_its_cities():
    assert stub["find_city"]("Kyoto") == KYOTO
    assert stub["find_city"]("lisbon")["category"] == "Tourist attractions in Lisbon"


def test_a_place_is_written_as_the_surfaces_row():
    answer = _kyoto()
    assert len(answer["places"]) == 8
    assert answer["next"] == 8 and answer["more"] == "More places"
    kiyomizu = answer["places"][5]
    assert kiyomizu["name"] == "Kiyomizu-dera"
    assert kiyomizu["description"] == "Buddhist temple in Kyoto, Japan"
    assert kiyomizu["page"] == "https://en.wikipedia.org/wiki/Kiyomizu-dera"
    assert kiyomizu["photo"].startswith("https://") and "/250px-" in kiyomizu["photo"]
    assert kiyomizu["credit"] == "Photo: Jordy Meow, CC BY-SA 3.0"
    assert kiyomizu["source"] == "https://commons.wikimedia.org/wiki/File:Kiyomizu.jpg"


def test_a_place_with_no_free_photo_has_no_photo_and_no_credit():
    ritsumeikan = _kyoto()["places"][4]
    assert ritsumeikan["name"] == "Ritsumeikan University"
    assert (ritsumeikan["photo"], ritsumeikan["credit"], ritsumeikan["source"]) == ("", "", "")


def test_a_photo_whose_author_commons_does_not_give_is_credited_to_commons():
    yasaka = _kyoto()["places"][2]
    assert yasaka["name"] == "Yasaka Shrine"
    assert yasaka["credit"] == "Photo on Wikimedia Commons, CC BY-SA 3.0"


def test_the_last_places_say_none_follow():
    answer = _kyoto(8)
    assert [place["name"] for place in answer["places"]][:2] == [
        "Heian Palace",
        "Kyoto Imperial Palace",
    ]
    assert answer["next"] == -1 and answer["more"] == ""


def test_no_name_asks_for_a_city():
    assert stub["find_city"]("") == {"reply": "Which city would you like places to see in?"}


@pytest.mark.parametrize(
    ("title", "found", "chosen"),
    [
        (
            "Kyoto",
            ["Tourist attractions in Kyoto Prefecture", "Tourist attractions in Kyoto"],
            "Tourist attractions in Kyoto",
        ),
        (
            "Nara, Nara",
            ["Tourist attractions in Nara Prefecture", "Tourist attractions in Nara (city)"],
            "Tourist attractions in Nara (city)",
        ),
        (
            "Jeju City",
            ["Tourist attractions in Jeju Province"],
            "Tourist attractions in Jeju Province",
        ),
        (
            "Cusco",
            ["Tourist attractions in the Department of Cusco"],
            "Tourist attractions in the Department of Cusco",
        ),
        ("Hoi An", ["Tourist attractions in Paris"], None),
    ],
)
def test_the_category_is_the_citys_own_then_its_citys_then_the_first_naming_it(
    title, found, chosen
):
    assert choose_category(title, found) == chosen


def test_an_authors_html_is_read_as_text():
    markup = '<a href="//commons.wikimedia.org/wiki/User:JordyMeow">Jordy  Meow</a>'
    assert text_of(markup) == "Jordy Meow"
    assert text_of("Arne M&uuml;seler") == "Arne Müseler"


class Wikipedia:
    """English Wikipedia's Action API, answering each request by what it asks."""

    def __init__(self, pages=None, categories=None, places=None, credits=None, error=None):
        self.asked: list[dict] = []
        self.agents: list[str] = []
        self.pages = pages or []
        self.categories = categories or []
        self.places = places or {}
        self.credits = credits or []
        self.error = error

    def get(self, url, params=None, headers=None, timeout=None):
        assert url == "https://en.wikipedia.org/w/api.php"
        self.asked.append(params)
        self.agents.append(headers["User-Agent"])
        if self.error:
            return httpx.Response(200, json={"error": self.error})
        if params.get("list") == "search":
            hits = [{"title": f"Category:{title}"} for title in self.categories]
            return httpx.Response(200, json={"query": {"search": hits}})
        if params.get("generator") == "search":
            return httpx.Response(200, json=self.places)
        if params.get("prop") == "imageinfo":
            return httpx.Response(200, json={"query": {"pages": self.credits}})
        return httpx.Response(200, json={"query": {"pages": self.pages}})


def _kyoto_page(**extra) -> dict:
    return {
        "title": "Kyoto",
        "fullurl": "https://en.wikipedia.org/wiki/Kyoto",
        "description": "City in the Kansai region of Japan",
        "coordinates": [{"lat": 35.01161, "lon": 135.76811}],
        **extra,
    }


def test_live_finds_the_city_and_its_category(monkeypatch):
    api = Wikipedia(
        pages=[_kyoto_page()],
        categories=["Tourist attractions in Kyoto Prefecture", "Tourist attractions in Kyoto"],
    )
    monkeypatch.setattr(wikipedia.httpx, "get", api.get)
    assert live["find_city"]("Kyōto") == KYOTO
    assert api.asked[0]["titles"] == "Kyōto" and api.asked[0]["redirects"] == 1
    assert api.asked[1]["srsearch"] == 'intitle:"Tourist attractions in" Kyoto'
    assert api.asked[1]["srnamespace"] == 14


def test_every_request_carries_gazetteers_user_agent(monkeypatch):
    api = Wikipedia(pages=[_kyoto_page()], categories=["Tourist attractions in Kyoto"])
    monkeypatch.setattr(wikipedia.httpx, "get", api.get)
    live["find_city"]("Kyoto")
    agent = f"Gazetteer/0.1.0 (https://github.com/retz8/a2uiverse-apps) httpx/{httpx.__version__}"
    assert api.agents == [agent, agent]


def test_live_asks_which_of_several_places_is_meant(monkeypatch):
    page = {"title": "Springfield", "fullurl": "x", "pageprops": {"disambiguation": ""}}
    monkeypatch.setattr(wikipedia.httpx, "get", Wikipedia(pages=[page]).get)
    assert live["find_city"]("Springfield") == {
        "reply": "Wikipedia has several places called Springfield. Which one do you mean?"
    }


def test_live_says_a_name_it_cannot_find(monkeypatch):
    page = {"title": "Atlantis City", "missing": True}
    monkeypatch.setattr(wikipedia.httpx, "get", Wikipedia(pages=[page]).get)
    assert live["find_city"]("Atlantis City") == {
        "reply": "Gazetteer couldn't find Atlantis City on Wikipedia."
    }


def test_live_says_a_city_with_no_category(monkeypatch):
    page = _kyoto_page(title="Hoi An", fullurl="https://en.wikipedia.org/wiki/Hoi_An")
    monkeypatch.setattr(wikipedia.httpx, "get", Wikipedia(pages=[page], categories=[]).get)
    assert live["find_city"]("Hoi An") == {
        "reply": "Wikipedia doesn't list places to see in Hoi An."
    }


def test_live_lists_places_in_the_searchs_order_with_their_credits(monkeypatch):
    places = {
        "continue": {"gsroffset": 8, "continue": "gsroffset||"},
        "query": {
            "pages": [
                {
                    "index": 2,
                    "title": "Kiyomizu-dera",
                    "description": "Buddhist temple in Kyoto, Japan",
                    "fullurl": "https://en.wikipedia.org/wiki/Kiyomizu-dera",
                    "pageimage": "Kiyomizu.jpg",
                    "thumbnail": {"source": "https://thumb.wikimedia.org/250px-Kiyomizu.jpg"},
                },
                {
                    "index": 1,
                    "title": "Ritsumeikan University",
                    "description": "Private university in Kyoto, Japan",
                    "fullurl": "https://en.wikipedia.org/wiki/Ritsumeikan_University",
                },
            ]
        },
    }
    credits = [
        {
            "title": "File:Kiyomizu.jpg",
            "imageinfo": [
                {
                    "descriptionurl": "https://commons.wikimedia.org/wiki/File:Kiyomizu.jpg",
                    "extmetadata": {
                        "Artist": {"value": '<a href="//commons.wikimedia.org">Jordy Meow</a>'},
                        "LicenseShortName": {"value": "CC BY-SA 3.0"},
                    },
                }
            ],
        }
    ]
    api = Wikipedia(places=places, credits=credits)
    monkeypatch.setattr(wikipedia.httpx, "get", api.get)
    answer = live["places_to_see"]("Tourist attractions in Kyoto", 35.01161, 135.76811, 0)
    assert [place["name"] for place in answer["places"]] == [
        "Ritsumeikan University",
        "Kiyomizu-dera",
    ]
    assert answer["places"][1]["credit"] == "Photo: Jordy Meow, CC BY-SA 3.0"
    assert answer["places"][0]["photo"] == ""
    assert answer["next"] == 8
    search = api.asked[0]
    assert search["gsrsearch"] == (
        'nearcoord:10km,35.01161,135.76811 deepcat:"Tourist attractions in Kyoto"'
    )
    assert (search["gsrlimit"], search["gsroffset"], search["pithumbsize"]) == (8, 0, 250)
    assert search["pilicense"] == "free"
    assert api.asked[1]["titles"] == "File:Kiyomizu.jpg"


def test_live_says_wikipedia_could_not_answer(monkeypatch):
    busy = {
        "code": "cirrussearch-too-busy-error",
        "info": "Search is currently too busy. Please try again later.",
    }
    monkeypatch.setattr(wikipedia.httpx, "get", Wikipedia(error=busy).get)
    assert live["places_to_see"]("Tourist attractions in Kyoto", 35.0, 135.7, 0) == {
        "reply": "Wikipedia couldn't be reached. Please try again in a moment."
    }
