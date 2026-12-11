"""Redletter's tools for the two model modes: the same three over Nager.Date or its snapshot.

`live` reads Nager.Date's v4; `stub` reads the snapshot kept in the repository, the first day of
its year standing as today. Each tool answers with the public holidays alone, or with an `error`
the model reports.
"""

from __future__ import annotations

from app.nager import Live, NagerError, NotCovered, Snapshot, snapshot

# The countries list_countries last answered with: the list Redletter writes into the select
# itself (`app.fill`), so the model never has to copy it whole (a2uiverse task 23.7).
_LISTED: dict[str, list[dict]] = {}


def listed_countries() -> list[dict] | None:
    """The countries list_countries last answered with, or None before it has answered."""
    return _LISTED.get("countries")


def _tools(source: Live | Snapshot) -> list:
    def list_countries() -> dict:
        """Lists the countries Redletter has public holidays for.

        Returns:
            An object with a `countries` list, each with an ISO 3166-1 alpha-2 `code` and a
            `name`, or an `error`.
        """
        try:
            countries = source.countries()
        except NagerError as error:
            return {"error": str(error)}
        _LISTED["countries"] = countries
        return {"countries": countries}

    def holidays_in_year(country_code: str, year: int) -> dict:
        """Fetches a country's public holidays in one year, in date order.

        Args:
            country_code: The country's ISO 3166-1 alpha-2 code, such as "JP".
            year: The year, such as 2027.

        Returns:
            An object with a `holidays` list, each with its `date` (YYYY-MM-DD), its English
            `name` and the `regions` it holds in (ISO 3166-2 codes, empty when it holds in the
            whole country), and how many there are, `count`; `covered: false` for a country with
            no holidays; or an `error`.
        """
        try:
            days = source.holidays(country_code.upper(), int(year))
        except NotCovered:
            return {"holidays": [], "covered": False}
        except NagerError as error:
            return {"error": str(error)}
        return {"holidays": [day.as_dict() for day in days], "count": len(days)}

    def next_holidays(country_code: str) -> dict:
        """Fetches a country's next public holidays from today, in date order.

        Args:
            country_code: The country's ISO 3166-1 alpha-2 code, such as "DE".

        Returns:
            An object with a `holidays` list as holidays_in_year gives it, the next few alone;
            `covered: false` for a country with no holidays; or an `error`.
        """
        try:
            days = source.next(country_code.upper())
        except NotCovered:
            return {"holidays": [], "covered": False}
        except NagerError as error:
            return {"error": str(error)}
        return {"holidays": [day.as_dict() for day in days]}

    return [list_countries, holidays_in_year, next_holidays]


STUB_TOOLS = _tools(snapshot())
LIVE_TOOLS = _tools(Live())
