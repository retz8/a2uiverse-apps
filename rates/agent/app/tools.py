"""Florin's tools for the two model modes: the same three over Frankfurter or its snapshot.

`live` reads Frankfurter's v2 API; `stub` reads the snapshot kept in the repository, the day it
was taken standing as today. Each tool answers as Frankfurter does, or with an `error` the model
reports.
"""

from __future__ import annotations

from app.frankfurter import FrankfurterError, Live, Snapshot, snapshot

# The currencies list_currencies last answered with: the list Florin writes into the selects
# itself (`app.fill`), so the model never has to copy it whole (a2uiverse task 23.7).
_LISTED: dict[str, list[dict]] = {}


def listed_currencies() -> list[dict] | None:
    """The currencies list_currencies last answered with, or None before it has answered."""
    return _LISTED.get("currencies")


def _tools(source: Live | Snapshot) -> list:
    def list_currencies() -> dict:
        """Lists the currencies Florin can convert between.

        Returns:
            An object with a `currencies` list, each with an ISO 4217 `code`, a `name` and a
            `symbol`.
        """
        try:
            currencies = source.currencies()
        except FrankfurterError as error:
            return {"error": str(error)}
        _LISTED["currencies"] = currencies
        return {"currencies": currencies}

    def latest_rate(base: str, quote: str) -> dict:
        """Fetches the latest rate of a pair: how much of `quote` one unit of `base` buys.

        Args:
            base: The ISO 4217 code of the currency to convert from, such as "USD".
            quote: The ISO 4217 code of the currency to convert to, such as "EUR".

        Returns:
            An object with the rate's `date`, `base`, `quote` and `rate`, or an `error`.
        """
        try:
            return source.latest(base.upper(), quote.upper()).as_dict()
        except FrankfurterError as error:
            return {"error": str(error)}

    def rates_over_range(base: str, quote: str, start_date: str, end_date: str) -> dict:
        """Fetches a pair's rate on each day of a range, oldest first.

        Args:
            base: The ISO 4217 code of the currency to convert from.
            quote: The ISO 4217 code of the currency to convert to.
            start_date: The range's first day, as YYYY-MM-DD.
            end_date: The range's last day, as YYYY-MM-DD.

        Returns:
            An object with a `rates` list, each with its `date`, `base`, `quote` and `rate`, or an
            `error`.
        """
        try:
            series = source.series(base.upper(), quote.upper(), start_date, end_date)
        except FrankfurterError as error:
            return {"error": str(error)}
        return {"rates": [rate.as_dict() for rate in series]}

    return [list_currencies, latest_rate, rates_over_range]


STUB_TOOLS = _tools(snapshot())
LIVE_TOOLS = _tools(Live())
