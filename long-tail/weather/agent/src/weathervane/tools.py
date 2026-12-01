"""Weathervane's two tools, for data alone: finding the place and fetching its forecast."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from langchain_core.tools import BaseTool, tool

from .open_meteo import OpenMeteo, Units, WeatherServiceError

logger = logging.getLogger(__name__)

FIND_PLACE = "find_place"
GET_FORECAST = "get_forecast"

UNREACHABLE = "The weather service could not be reached."


def make_tools(open_meteo: OpenMeteo) -> list[BaseTool]:
    """The two tools, asking the Open-Meteo given."""

    @tool(FIND_PLACE, parse_docstring=True)
    async def find_place(name: str) -> dict[str, Any]:
        """Finds a place by its name and returns the first match.

        The match carries the place's full name, with its region and country, and its
        latitude and longitude. An error is returned when nothing matches or the weather
        service could not be reached.

        Args:
            name: The place's name as the person wrote it, such as "Lisbon".
        """
        try:
            place = await open_meteo.find_place(name)
        except WeatherServiceError:
            logger.warning("The place search failed for %r", name, exc_info=True)
            return {"error": UNREACHABLE}
        if place is None:
            return {"error": f"No place called {name!r} was found."}
        return place.as_tool_result()

    @tool(GET_FORECAST, parse_docstring=True)
    async def get_forecast(
        latitude: float, longitude: float, units: Units = "metric", day: str | None = None
    ) -> dict[str, Any]:
        """Fetches the weather at a place found with find_place.

        Without a day, returns the conditions now and one row per day for the next seven
        days. With a day, returns that day's hours, every third hour from midnight. Either
        carries the credit to show beside the data. An error is returned when the weather
        service could not be reached.

        Args:
            latitude: The place's latitude, from find_place.
            longitude: The place's longitude, from find_place.
            units: "metric" for Celsius and km/h, "imperial" for Fahrenheit and mph.
            day: A date as YYYY-MM-DD, for that day's hours.
        """
        try:
            if day is None:
                return await open_meteo.forecast(latitude, longitude, units)
            try:
                when = date.fromisoformat(day)
            except ValueError:
                return {"error": f"{day!r} is not a date written as YYYY-MM-DD."}
            return await open_meteo.hours(latitude, longitude, when, units)
        except WeatherServiceError:
            logger.warning("The forecast failed at %s, %s", latitude, longitude, exc_info=True)
            return {"error": UNREACHABLE}

    return [find_place, get_forecast]
