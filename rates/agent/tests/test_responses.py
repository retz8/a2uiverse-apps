"""Deterministic mode: a question opens the converter, a press answers in place."""

from __future__ import annotations

import pytest

from a2ui_agent_kit.catalog import catalog_context

from app import surfaces
from app.config import CONFIG
from app.responses import ACTIONS, DEFAULT_AMOUNT, build_response, build_text_response

validate_payload = catalog_context(CONFIG).validate_payload


def _a2ui(messages: list[dict]) -> list[dict]:
    return [m for m in messages if "paintMeta" not in m]


def _ops(messages: list[dict]) -> list[str]:
    return [next(k for k in m if k != "version") for m in _a2ui(messages)]


def _model(messages: list[dict]) -> dict:
    return next(m["updateDataModel"]["value"] for m in messages if "updateDataModel" in m)


def _press(name: str, base: str, quote: str, surface_id: str = "rates-7") -> list[dict]:
    return build_response({"name": name, "surfaceId": surface_id, "context": {"from": base, "to": quote}})


class TestTextPath:
    def test_a_question_opens_the_converter_on_the_default_pair(self):
        messages = build_text_response("How much is 100 dollars in euros?")
        assert _ops(messages) == ["createSurface", "updateDataModel", "updateComponents"]
        model = _model(messages)
        assert model["amount"] == DEFAULT_AMOUNT
        assert model["choice"] == {"from": "USD", "to": "EUR"}
        assert model["quote"]["base"] == "USD" and model["quote"]["quote"] == "EUR"
        assert isinstance(model["quote"]["rate"], float)

    def test_it_offers_every_currency_and_no_crypto(self):
        options = _model(build_text_response("x"))["currencies"]
        codes = [option["value"] for option in options]
        assert len(codes) == 161
        assert "BTC" not in codes
        assert {"value": "JPY", "label": "JPY · Japanese Yen"} in options

    def test_it_shows_the_last_seven_days_newest_first(self):
        rows = _model(build_text_response("x"))["rows"]
        assert len(rows) == surfaces.DAYS
        assert [row["date"] for row in rows] == sorted((row["date"] for row in rows), reverse=True)

    def test_its_title_is_the_pair(self):
        meta = build_text_response("x")[0]["paintMeta"]
        assert meta["title"] == "USD to EUR"

    def test_the_surface_is_catalog_conformant(self):
        validate_payload(_a2ui(build_text_response("anything")))

    def test_every_question_gets_its_own_surface(self):
        first = _a2ui(build_text_response("a"))[0]["createSurface"]["surfaceId"]
        second = _a2ui(build_text_response("b"))[0]["createSurface"]["surfaceId"]
        assert first != second


class TestPresses:
    def test_a_currency_chosen_answers_with_the_new_pair_in_place(self):
        messages = _press(surfaces.CHOOSE, "USD", "JPY")
        assert _ops(messages) == ["updateDataModel"] * 3
        by_path = {m["updateDataModel"]["path"]: m["updateDataModel"]["value"] for m in messages}
        assert set(by_path) == {"/choice", "/quote", "/rows"}
        assert by_path["/choice"] == {"from": "USD", "to": "JPY"}
        assert by_path["/quote"]["quote"] == "JPY"
        assert all(m["updateDataModel"]["surfaceId"] == "rates-7" for m in messages)

    def test_the_swap_reverses_the_pair(self):
        messages = _press(surfaces.SWAP, "USD", "EUR")
        quote = next(m["updateDataModel"]["value"] for m in messages if m["updateDataModel"]["path"] == "/quote")
        assert (quote["base"], quote["quote"]) == ("EUR", "USD")

    def test_a_press_never_writes_the_amount(self):
        for name in ACTIONS:
            paths = [m["updateDataModel"]["path"] for m in _press(name, "GBP", "KRW")]
            assert "/amount" not in paths and "/" not in paths

    @pytest.mark.parametrize("name", ACTIONS)
    def test_each_answer_is_catalog_conformant(self, name):
        validate_payload(_press(name, "GBP", "KRW"))

    def test_an_unknown_currency_is_visibly_unhandled(self):
        assert "invalid currency: XYZ" in str(_press(surfaces.CHOOSE, "USD", "XYZ"))

    def test_an_unknown_event_is_visibly_unhandled(self):
        messages = build_response({"name": "no-such-event", "surfaceId": "s-1", "context": {}})
        assert "Unhandled event: no-such-event" in str(messages)
