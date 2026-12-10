"""Deterministic mode: a question opens a city's places, "More places" answers in place."""

from __future__ import annotations

import pytest

from a2ui_agent_kit.catalog import catalog_context

from app import surfaces
from app.config import CONFIG
from app.responses import ACTIONS, build_response, build_text_response

validate_payload = catalog_context(CONFIG).validate_payload

KYOTO = {
    "category": "Tourist attractions in Kyoto",
    "latitude": 35.01161,
    "longitude": 135.76811,
}


def _a2ui(messages: list[dict]) -> list[dict]:
    return [m for m in messages if "paintMeta" not in m]


def _ops(messages: list[dict]) -> list[str]:
    return [next(k for k in m if k != "version") for m in _a2ui(messages)]


def _model(messages: list[dict]) -> dict:
    """The data model a paint writes, one path at a time."""
    return {
        m["updateDataModel"]["path"].lstrip("/"): m["updateDataModel"]["value"]
        for m in messages
        if "updateDataModel" in m
    }


def _press(offset: int, **context) -> list[dict]:
    return build_response(
        {
            "name": surfaces.MORE,
            "surfaceId": "places-7",
            "context": {**KYOTO, "offset": offset, **context},
        }
    )


def _by_path(messages: list[dict]) -> dict:
    return {m["updateDataModel"]["path"]: m["updateDataModel"]["value"] for m in messages}


class TestTextPath:
    def test_a_question_naming_no_city_of_the_snapshot_opens_on_kyoto(self):
        messages = build_text_response("What is there to see in Osaka?")
        assert _ops(messages) == ["createSurface", *["updateDataModel"] * 4, "updateComponents"]
        paths = [m["updateDataModel"]["path"] for m in _a2ui(messages) if "updateDataModel" in m]
        assert paths == ["/city", "/search", "/places", "/more"]
        model = _model(messages)
        assert model["city"] == {
            "title": "Kyoto",
            "description": "City in the Kansai region of Japan",
        }
        assert model["search"] == {**KYOTO, "next": 8}
        assert [place["name"] for place in model["places"]][:3] == [
            "Kyoto University",
            "Fushimi Inari-taisha",
            "Yasaka Shrine",
        ]
        assert len(model["places"]) == 8
        assert model["more"] == "More places"

    def test_a_question_naming_a_city_of_the_snapshot_opens_on_it(self):
        model = _model(build_text_response("I'm in Lisbon from 1 to 5 May, what should I see?"))
        assert model["city"]["title"] == "Lisbon"
        assert model["places"][1]["name"] == "Belém Tower"

    def test_its_title_names_the_city(self):
        meta = build_text_response("Seoul")[0]["paintMeta"]
        assert meta["title"] == "Places to see in Seoul"

    def test_the_surface_is_catalog_conformant(self):
        validate_payload(_a2ui(build_text_response("anything")))

    def test_every_question_gets_its_own_surface(self):
        first = _a2ui(build_text_response("a"))[0]["createSurface"]["surfaceId"]
        second = _a2ui(build_text_response("b"))[0]["createSurface"]["surfaceId"]
        assert first != second

    def test_the_tree_closes_on_wikipedias_licence(self):
        components = _a2ui(build_text_response("x"))[-1]["updateComponents"]["components"]
        line = next(c for c in components if c["id"] == "wikipedia")
        assert line["text"] == "Text from Wikipedia, under CC BY-SA 4.0"
        assert line["url"] == "https://creativecommons.org/licenses/by-sa/4.0/"


class TestPresses:
    def test_more_places_adds_the_next_eight_each_at_its_own_index(self):
        messages = _press(8)
        assert _ops(messages) == ["updateDataModel"] * 10
        model = _by_path(messages)
        assert list(model) == [f"/places/{n}" for n in range(8, 16)] + ["/search/next", "/more"]
        assert model["/places/8"]["name"] == "Heian Palace"
        assert all(m["updateDataModel"]["surfaceId"] == "places-7" for m in messages)

    def test_the_last_places_take_the_button_away(self):
        model = _by_path(_press(8))
        assert model["/search/next"] == -1
        assert model["/more"] == ""

    def test_a_press_never_writes_the_places_whole_the_city_or_the_search(self):
        paths = _by_path(_press(8))
        assert not {"/", "/places", "/city", "/search"} & set(paths)

    @pytest.mark.parametrize("name", ACTIONS)
    def test_each_answer_is_catalog_conformant(self, name):
        validate_payload(_press(8))

    def test_a_press_with_no_places_to_follow_is_visibly_unhandled(self):
        assert "no more places follow" in str(_press(-1))

    def test_a_category_the_snapshot_lacks_is_visibly_unhandled(self):
        assert "Tourist attractions in Atlantis" in str(
            _press(8, category="Tourist attractions in Atlantis")
        )

    def test_an_unknown_event_is_visibly_unhandled(self):
        messages = build_response({"name": "no-such-event", "surfaceId": "s-1", "context": {}})
        assert "Unhandled event: no-such-event" in str(messages)
