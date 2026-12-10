"""The tools of the two model modes: the snapshot for `stub`, Nager.Date for `live`."""

from __future__ import annotations

import httpx

from app import nager
from app.nager import Live
from app.tools import LIVE_TOOLS, STUB_TOOLS

stub = {tool.__name__: tool for tool in STUB_TOOLS}
live = {tool.__name__: tool for tool in LIVE_TOOLS}


def test_both_modes_hold_the_same_three_tools():
    names = ["list_countries", "holidays_in_year", "next_holidays"]
    assert [t.__name__ for t in STUB_TOOLS] == names
    assert [t.__name__ for t in LIVE_TOOLS] == names


def test_the_snapshot_lists_its_three_countries():
    assert stub["list_countries"]() == {
        "countries": [
            {"code": "DE", "name": "Germany"},
            {"code": "JP", "name": "Japan"},
            {"code": "US", "name": "United States"},
        ]
    }


def test_a_year_is_its_public_holidays_alone():
    answer = stub["holidays_in_year"]("us", 2027)
    holidays = answer["holidays"]
    assert len(holidays) == 13 == answer["count"]
    assert holidays[0] == {"date": "2027-01-01", "name": "New Year's Day", "regions": []}


def test_a_regional_holiday_names_its_regions():
    holidays = stub["holidays_in_year"]("DE", 2027)["holidays"]
    assert {"date": "2027-01-06", "name": "Epiphany", "regions": ["DE-BW", "DE-BY", "DE-ST"]} in holidays


def test_the_next_holidays_are_the_first_five_from_today():
    holidays = stub["next_holidays"]("JP")["holidays"]
    assert [day["date"] for day in holidays] == [
        "2027-01-01",
        "2027-01-11",
        "2027-02-11",
        "2027-02-23",
        "2027-03-21",
    ]


def test_a_year_outside_the_snapshot_is_an_error_the_model_reports():
    assert stub["holidays_in_year"]("JP", 2032) == {
        "error": "Nager.Date answered 400: The specified year '2032' is not supported."
    }


def test_live_asks_nager_dates_v4(monkeypatch):
    asked = []

    def get(url, timeout=None):
        asked.append(url)
        return httpx.Response(
            200,
            json=[
                {
                    "date": "2027-05-01",
                    "name": "Labour Day",
                    "countryCode": "DE",
                    "nationalHoliday": True,
                    "subdivisionCodes": None,
                    "holidayTypes": ["Public"],
                },
                {
                    "date": "2027-05-08",
                    "name": "Truman Day",
                    "countryCode": "US",
                    "nationalHoliday": False,
                    "subdivisionCodes": ["US-MO"],
                    "holidayTypes": ["School", "Authorities"],
                },
            ],
        )

    monkeypatch.setattr(nager.httpx, "get", get)
    assert [day.name for day in Live().holidays("DE", 2027)] == ["Labour Day"]
    assert asked == ["https://nagerholidays.com/api/v4/Holidays/DE/2027"]


def test_live_reads_no_content_as_a_country_with_no_holidays(monkeypatch):
    monkeypatch.setattr(nager.httpx, "get", lambda url, timeout=None: httpx.Response(204))
    assert live["holidays_in_year"]("TH", 2027) == {"holidays": [], "covered": False}
    assert live["next_holidays"]("TH") == {"holidays": [], "covered": False}


def test_live_reports_a_refusal_in_nager_dates_words(monkeypatch):
    def get(url, timeout=None):
        return httpx.Response(
            400,
            json={
                "title": "One or more validation errors occurred.",
                "status": 400,
                "errors": {"year": ["The specified year '2032' is not supported."]},
            },
        )

    monkeypatch.setattr(nager.httpx, "get", get)
    assert live["holidays_in_year"]("JP", 2032) == {
        "error": "Nager.Date answered 400: The specified year '2032' is not supported."
    }


def test_live_reports_an_unknown_country(monkeypatch):
    def get(url, timeout=None):
        return httpx.Response(404, json={"title": "Unknown country code", "status": 404, "detail": "The country code provided is invalid or not recognized."})

    monkeypatch.setattr(nager.httpx, "get", get)
    assert live["next_holidays"]("XX") == {
        "error": "Nager.Date answered 404: The country code provided is invalid or not recognized."
    }
