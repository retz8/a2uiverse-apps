"""Deterministic mode: a question opens Japan's holidays over Golden Week, a press answers in place."""

from __future__ import annotations

import pytest

from a2ui_agent_kit.catalog import catalog_context

from app import surfaces
from app.config import CONFIG
from app.responses import ACTIONS, DEFAULT_END, DEFAULT_START, build_response, build_text_response

validate_payload = catalog_context(CONFIG).validate_payload


def _a2ui(messages: list[dict]) -> list[dict]:
    return [m for m in messages if "paintMeta" not in m]


def _ops(messages: list[dict]) -> list[str]:
    return [next(k for k in m if k != "version") for m in _a2ui(messages)]


def _model(messages: list[dict]) -> dict:
    return next(m["updateDataModel"]["value"] for m in messages if "updateDataModel" in m)


def _press(country: str, start: str = DEFAULT_START, end: str = DEFAULT_END) -> list[dict]:
    context = {"country": country, "start": start, "end": end}
    return build_response({"name": surfaces.CHOOSE, "surfaceId": "holidays-7", "context": context})


def _by_path(messages: list[dict]) -> dict:
    return {m["updateDataModel"]["path"]: m["updateDataModel"]["value"] for m in messages}


class TestTextPath:
    def test_a_question_opens_japan_over_golden_week(self):
        messages = build_text_response("Are there holidays in Japan during Golden Week?")
        assert _ops(messages) == ["createSurface", "updateDataModel", "updateComponents"]
        model = _model(messages)
        assert model["choice"] == "JP"
        assert model["period"] == {
            "start": "2027-04-29",
            "end": "2027-05-05",
            "label": "29 April to 5 May 2027",
        }
        assert [row["name"] for row in model["days"]] == [
            "Shōwa Day",
            "Constitution Memorial Day",
            "Greenery Day",
            "Children's Day",
        ]
        assert model["none"] == ""

    def test_it_counts_the_year_and_holds_its_rows(self):
        year = _model(build_text_response("x"))["year"]
        assert year["year"] == 2027
        assert year["count"] == 16 == len(year["days"])

    def test_it_offers_the_snapshots_countries(self):
        assert _model(build_text_response("x"))["countries"] == [
            {"value": "DE", "label": "Germany"},
            {"value": "JP", "label": "Japan"},
            {"value": "US", "label": "United States"},
        ]

    def test_its_title_is_the_country_and_the_days(self):
        meta = build_text_response("x")[0]["paintMeta"]
        assert meta["title"] == "Japan, 29 April to 5 May 2027"

    def test_the_surface_is_catalog_conformant(self):
        validate_payload(_a2ui(build_text_response("anything")))

    def test_every_question_gets_its_own_surface(self):
        first = _a2ui(build_text_response("a"))[0]["createSurface"]["surfaceId"]
        second = _a2ui(build_text_response("b"))[0]["createSurface"]["surfaceId"]
        assert first != second


class TestPresses:
    def test_a_country_chosen_answers_with_its_rows_in_place(self):
        messages = _press("DE")
        assert _ops(messages) == ["updateDataModel"] * 4
        model = _by_path(messages)
        assert set(model) == {"/choice", "/days", "/none", "/year"}
        assert model["/choice"] == "DE"
        assert model["/days"] == [{"date": "2027-05-01", "name": "Labour Day", "note": ""}]
        assert model["/year"]["count"] == 19
        assert all(m["updateDataModel"]["surfaceId"] == "holidays-7" for m in messages)

    def test_days_with_no_holiday_say_so_and_name_the_next(self):
        model = _by_path(_press("US"))
        assert model["/days"] == []
        assert model["/none"] == (
            "No public holidays in these days. The next is Memorial Day, on Mon 31 May 2027."
        )

    def test_a_regional_holiday_carries_its_regions(self):
        rows = _by_path(_press("DE", "2027-01-01", "2027-01-10"))["/days"]
        assert rows[1] == {
            "date": "2027-01-06",
            "name": "Epiphany",
            "note": "In some regions only: DE-BW, DE-BY, DE-ST",
        }

    def test_only_public_holidays_are_rows(self):
        # Truman Day, 8 May, is a school and authorities day in Missouri, not a public holiday.
        names = [row["name"] for row in _by_path(_press("US"))["/year"]["days"]]
        assert "Truman Day" not in names and "Lincoln's Birthday" not in names
        assert len(names) == 13

    def test_no_days_named_shows_the_next_holidays(self):
        model = _by_path(_press("DE", "", ""))
        assert [row["date"] for row in model["/days"]] == [
            "2027-01-01",
            "2027-01-06",
            "2027-03-08",
            "2027-03-26",
            "2027-03-28",
        ]
        assert model["/year"]["year"] == 2027

    def test_a_press_never_writes_the_period(self):
        paths = _by_path(_press("DE"))
        assert "/period" not in paths and "/" not in paths

    @pytest.mark.parametrize("name", ACTIONS)
    def test_each_answer_is_catalog_conformant(self, name):
        validate_payload(_press("DE"))

    def test_a_country_the_snapshot_lacks_is_visibly_unhandled(self):
        assert "Unknown country code" in str(_press("TH"))

    def test_an_unknown_event_is_visibly_unhandled(self):
        messages = build_response({"name": "no-such-event", "surfaceId": "s-1", "context": {}})
        assert "Unhandled event: no-such-event" in str(messages)


@pytest.mark.parametrize(
    ("start", "end", "label"),
    [
        ("2027-04-29", "2027-05-05", "29 April to 5 May 2027"),
        ("2027-05-01", "2027-05-07", "1 to 7 May 2027"),
        ("2027-12-28", "2028-01-03", "28 December 2027 to 3 January 2028"),
        ("2027-05-01", "2027-05-01", "1 May 2027"),
        ("", "", "Next holidays"),
    ],
)
def test_the_heading_names_the_days(start, end, label):
    assert surfaces.period_label(start, end) == label
