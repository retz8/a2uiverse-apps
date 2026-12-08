"""The tools of the two model modes: the snapshot for `stub`, Frankfurter for `live`."""

from __future__ import annotations

import httpx
import pytest

from app import frankfurter
from app.frankfurter import Live, round_as_frankfurter, snapshot
from app.tools import LIVE_TOOLS, STUB_TOOLS

stub = {tool.__name__: tool for tool in STUB_TOOLS}


def test_both_modes_hold_the_same_three_tools():
    names = ["list_currencies", "latest_rate", "rates_over_range"]
    assert [t.__name__ for t in STUB_TOOLS] == names
    assert [t.__name__ for t in LIVE_TOOLS] == names


def test_currencies_are_currencies_alone():
    currencies = stub["list_currencies"]()["currencies"]
    assert len(currencies) == 161
    assert {"code": "KRW", "name": "South Korean Won", "symbol": "₩"} in currencies


def test_a_euro_pair_is_the_snapshot_as_served():
    rate = stub["latest_rate"]("eur", "jpy")
    assert rate == {"date": snapshot().today, "base": "EUR", "quote": "JPY", "rate": 174.3}


def test_any_other_pair_is_the_ratio_of_its_euro_rates():
    rate = stub["latest_rate"]("USD", "JPY")["rate"]
    assert rate == round_as_frankfurter(174.3 / 1.0851)


def test_a_range_is_each_day_oldest_first():
    days = snapshot().days
    rates = stub["rates_over_range"]("USD", "EUR", days[0], days[-1])["rates"]
    assert [r["date"] for r in rates] == days


def test_an_unknown_currency_is_an_error_the_model_reports():
    assert stub["latest_rate"]("USD", "XYZ") == {
        "error": "Frankfurter answered 422: invalid currency: XYZ"
    }


@pytest.mark.parametrize(
    ("rate", "rounded"),
    [(0.921574, 0.92157), (160.6312, 160.63), (1315.5438, 1315.54), (0.000760141, 0.00076014)],
)
def test_rates_are_rounded_as_frankfurter_rounds_them(rate, rounded):
    assert round_as_frankfurter(rate) == rounded


def test_live_asks_frankfurter_v2(monkeypatch):
    asked = []

    def get(url, params=None, timeout=None):
        asked.append((url, params))
        return httpx.Response(200, json={"date": "2026-12-08", "base": "USD", "quote": "EUR", "rate": 0.9216})

    monkeypatch.setattr(frankfurter.httpx, "get", get)
    assert Live().latest("USD", "EUR").rate == 0.9216
    assert asked == [("https://api.frankfurter.dev/v2/rate/USD/EUR", None)]


def test_live_reports_a_refusal_in_frankfurters_words(monkeypatch):
    def get(url, params=None, timeout=None):
        return httpx.Response(422, json={"status": 422, "message": "invalid currency: XYZ"})

    monkeypatch.setattr(frankfurter.httpx, "get", get)
    live = {tool.__name__: tool for tool in LIVE_TOOLS}
    assert live["latest_rate"]("USD", "XYZ") == {"error": "Frankfurter answered 422: invalid currency: XYZ"}
