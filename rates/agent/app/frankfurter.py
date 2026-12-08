"""Frankfurter's v2 API, read live or from the snapshot kept in the repository.

Florin reads three things: the list of currencies, a pair's latest rate, and a pair's rates
over a range of days. `live` asks Frankfurter (https://frankfurter.dev/) for each, with no key.
`deterministic` and `stub` read the snapshot `scripts/take_snapshot.py` took: Frankfurter's list
of currencies and its euro rates for every currency over one week, each answer as served.

A pair the snapshot does not hold directly is the ratio of its two euro rates, rounded as
Frankfurter rounds its own answers, so it can differ from Frankfurter's in the last figure.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path

import httpx

API = "https://api.frankfurter.dev/v2"

SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshot"

# Frankfurter lists currencies, cryptocurrencies and metals; Florin offers currencies alone.
CURRENCY_TYPE = "currency"

# The snapshot's rates are euro rates.
SNAPSHOT_BASE = "EUR"

_TIMEOUT = httpx.Timeout(10.0)


class FrankfurterError(RuntimeError):
    """Frankfurter refused the request or could not be reached."""


@dataclass(frozen=True)
class Rate:
    date: str
    base: str
    quote: str
    rate: float

    def as_dict(self) -> dict:
        return {"date": self.date, "base": self.base, "quote": self.quote, "rate": self.rate}


def round_as_frankfurter(rate: float) -> float:
    """Five significant figures, and never fewer than two decimals, as Frankfurter's answers
    read on 2026-12-08 (0.83512, 160.63, 1315.54, 0.00076014)."""
    if rate == 0 or not math.isfinite(rate):
        return rate
    digits = max(2, 5 - (math.floor(math.log10(abs(rate))) + 1))
    return round(rate, digits)


def _get(path: str, params: dict | None = None) -> object:
    try:
        response = httpx.get(f"{API}{path}", params=params, timeout=_TIMEOUT)
    except httpx.HTTPError as error:
        raise FrankfurterError(f"Frankfurter could not be reached: {error}") from error
    if response.status_code != 200:
        try:
            message = response.json().get("message", response.text)
        except ValueError:
            message = response.text
        raise FrankfurterError(f"Frankfurter answered {response.status_code}: {message}")
    return response.json()


def _currencies(entries: list[dict]) -> list[dict]:
    return [
        {"code": entry["iso_code"], "name": entry["name"], "symbol": entry.get("symbol")}
        for entry in entries
        if entry.get("type") == CURRENCY_TYPE
    ]


class Live:
    """Frankfurter itself."""

    def currencies(self) -> list[dict]:
        return _currencies(_get("/currencies"))  # type: ignore[arg-type]

    def latest(self, base: str, quote: str) -> Rate:
        answer = _get(f"/rate/{base}/{quote}")
        return Rate(answer["date"], answer["base"], answer["quote"], answer["rate"])  # type: ignore[index]

    def series(self, base: str, quote: str, start: str, end: str) -> list[Rate]:
        answer = _get("/rates", {"base": base, "quotes": quote, "from": start, "to": end})
        return [Rate(row["date"], row["base"], row["quote"], row["rate"]) for row in answer]  # type: ignore[union-attr]


class Snapshot:
    """The snapshot: Frankfurter's answers as served on the day it was taken."""

    def __init__(self, directory: Path = SNAPSHOT_DIR) -> None:
        self._currencies = json.loads((directory / "currencies.json").read_text(encoding="utf-8"))
        rows = json.loads((directory / "rates.json").read_text(encoding="utf-8"))
        # Every euro rate by day and currency; the euro is one euro on every day.
        self._euro: dict[str, dict[str, float]] = {}
        for row in rows:
            self._euro.setdefault(row["date"], {SNAPSHOT_BASE: 1.0})[row["quote"]] = row["rate"]
        self.days = sorted(self._euro)

    @property
    def today(self) -> str:
        """The snapshot's latest day, which `deterministic` and `stub` take as today."""
        return self.days[-1]

    def currencies(self) -> list[dict]:
        return _currencies(self._currencies)

    def _rate(self, day: str, base: str, quote: str) -> Rate | None:
        rates = self._euro.get(day, {})
        if base not in rates or quote not in rates:
            return None
        return Rate(day, base, quote, round_as_frankfurter(rates[quote] / rates[base]))

    def _check(self, *codes: str) -> None:
        known = {currency["code"] for currency in self.currencies()}
        for code in codes:
            if code not in known:
                raise FrankfurterError(f"Frankfurter answered 422: invalid currency: {code}")

    def latest(self, base: str, quote: str) -> Rate:
        self._check(base, quote)
        for day in reversed(self.days):
            rate = self._rate(day, base, quote)
            if rate is not None:
                return rate
        raise FrankfurterError(f"Frankfurter answered 404: no rate for {base} to {quote}")

    def series(self, base: str, quote: str, start: str, end: str) -> list[Rate]:
        self._check(base, quote)
        days = [day for day in self.days if start <= day <= end]
        return [rate for day in days if (rate := self._rate(day, base, quote)) is not None]


@cache
def snapshot() -> Snapshot:
    return Snapshot()


def week_ending(day: str, days: int = 7) -> tuple[str, str]:
    """The first and last day of the `days` days ending on `day`, as ISO dates."""
    end = date.fromisoformat(day)
    start = date.fromordinal(end.toordinal() - (days - 1))
    return start.isoformat(), end.isoformat()
