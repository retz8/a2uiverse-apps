"""Nager.Date's v4, read live or from the snapshot kept in the repository.

Redletter reads three things: the countries Nager.Date covers, a country's holidays in a year, and
a country's next holidays. `live` asks Nager.Date's Community API version 4
(https://nagerholidays.com/api) for each, with no key. `deterministic` and `stub` read the snapshot
`scripts/take_snapshot.py` took: the holidays of Japan, Germany and the United States in 2027 and
the list of countries cut to those three, each answer as served. The snapshot stands as of the
first day of its year.

A holiday is a row only when its types include `Public`; the others (bank, school, authorities,
optional, observance) are left out here, for every mode alike.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path

import httpx

API = "https://nagerholidays.com/api/v4"

SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshot"

# The year and the countries the snapshot holds, and the day it stands as today.
SNAPSHOT_YEAR = 2027
SNAPSHOT_COUNTRIES = ("JP", "DE", "US")
SNAPSHOT_TODAY = f"{SNAPSHOT_YEAR}-01-01"

PUBLIC = "Public"

# How many holidays a question naming no days is shown.
NEXT = 5

_TIMEOUT = httpx.Timeout(10.0)


class NagerError(RuntimeError):
    """Nager.Date refused the request or could not be reached."""


class NotCovered(NagerError):
    """Nager.Date lists the country and holds no holidays for it."""


@dataclass(frozen=True)
class Holiday:
    date: str
    name: str
    # The ISO 3166-2 codes of the regions it holds in, as Nager.Date gives them; empty when it
    # holds in the whole country.
    regions: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {"date": self.date, "name": self.name, "regions": list(self.regions)}


def public(entries: list[dict]) -> list[Holiday]:
    """The public holidays of Nager.Date's answer, in its order."""
    return [
        Holiday(entry["date"], entry["name"], tuple(entry.get("subdivisionCodes") or ()))
        for entry in entries
        if PUBLIC in (entry.get("holidayTypes") or ())
    ]


def _get(path: str, *, country: str = "") -> object:
    try:
        response = httpx.get(f"{API}{path}", timeout=_TIMEOUT)
    except httpx.HTTPError as error:
        raise NagerError(f"Nager.Date could not be reached: {error}") from error
    if response.status_code == 204:
        raise NotCovered(f"Nager.Date has no public holidays for {country}")
    if response.status_code != 200:
        raise NagerError(f"Nager.Date answered {response.status_code}: {_problem(response)}")
    return response.json()


def _problem(response: httpx.Response) -> str:
    """What a refusal says: its errors' messages, else its detail or title, else its body."""
    try:
        body = response.json()
    except ValueError:
        return response.text
    errors = [message for messages in (body.get("errors") or {}).values() for message in messages]
    return " ".join(errors) or body.get("detail") or body.get("title") or response.text


def _countries(entries: list[dict]) -> list[dict]:
    return [{"code": entry["countryCode"], "name": entry["name"]} for entry in entries]


class Live:
    """Nager.Date itself."""

    def countries(self) -> list[dict]:
        return _countries(_get("/Countries/Available"))  # type: ignore[arg-type]

    def holidays(self, country: str, year: int) -> list[Holiday]:
        return public(_get(f"/Holidays/{country}/{year}", country=country))  # type: ignore[arg-type]

    def next(self, country: str) -> list[Holiday]:
        return public(_get(f"/Holidays/{country}/Next", country=country))[:NEXT]  # type: ignore[arg-type]


class Snapshot:
    """The snapshot: Nager.Date's answers as served on the day it was taken."""

    def __init__(self, directory: Path = SNAPSHOT_DIR) -> None:
        self._countries = json.loads((directory / "countries.json").read_text(encoding="utf-8"))
        self._holidays: dict[str, list[dict]] = json.loads(
            (directory / "holidays.json").read_text(encoding="utf-8")
        )

    @property
    def today(self) -> str:
        """The day `deterministic` and `stub` take as today."""
        return SNAPSHOT_TODAY

    def countries(self) -> list[dict]:
        return _countries(self._countries)

    def _year(self, country: str) -> list[dict]:
        if country not in self._holidays:
            raise NagerError("Nager.Date answered 404: Unknown country code")
        return self._holidays[country]

    def holidays(self, country: str, year: int) -> list[Holiday]:
        entries = self._year(country)
        if year != SNAPSHOT_YEAR:
            raise NagerError(f"Nager.Date answered 400: The specified year '{year}' is not supported.")
        return public(entries)

    def next(self, country: str) -> list[Holiday]:
        return [day for day in public(self._year(country)) if day.date >= self.today][:NEXT]


@cache
def snapshot() -> Snapshot:
    return Snapshot()


def in_period(source: Live | Snapshot, country: str, start: str, end: str) -> list[Holiday]:
    """A country's public holidays from `start` to `end`, both ISO dates, the turn of a year
    taking each year's list."""
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    days: list[Holiday] = []
    for year in range(first.year, last.year + 1):
        days += [day for day in source.holidays(country, year) if start <= day.date <= end]
    return days


def next_after(source: Live | Snapshot, country: str, end: str) -> Holiday | None:
    """The country's first public holiday after `end`, from that year's list and the next's."""
    year = date.fromisoformat(end).year
    for candidate in (year, year + 1):
        try:
            later = [day for day in source.holidays(country, candidate) if day.date > end]
        except NotCovered:
            raise
        except NagerError:
            return None
        if later:
            return later[0]
    return None
