"""Open-Meteo's place search and forecast, read into what Weathervane's tools hand the model.

Open-Meteo's free service needs no key. Its terms ask for a link to it next to any data it
supplied, so every forecast carries the credit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Literal

import httpx

PLACE_SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

CREDIT_TEXT = "Weather data by Open-Meteo.com"
CREDIT_URL = "https://open-meteo.com/"

FORECAST_DAYS = 7
"""Open-Meteo's own default length of a forecast."""

HOUR_STEP = 3
"""A day's hours are shown every third hour from midnight: eight rows."""

Units = Literal["metric", "imperial"]

_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# Open-Meteo's words for the WMO weather codes (its docs, "WMO Weather interpretation codes"),
# with 48 said plainly and the footnote marks left out.
_CONDITIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    97: "Heavy thunderstorm",
    99: "Thunderstorm with heavy hail",
}

_UNIT_PARAMS: dict[str, dict[str, str]] = {
    "metric": {},
    "imperial": {"temperature_unit": "fahrenheit", "wind_speed_unit": "mph"},
}


class WeatherServiceError(Exception):
    """Open-Meteo could not be reached, or refused the request."""


@dataclass(frozen=True)
class Place:
    """The first match of a place search."""

    name: str
    region: str | None
    country: str | None
    latitude: float
    longitude: float

    @property
    def full_name(self) -> str:
        """The place with its region and country, a region that repeats the name said once."""
        parts = [self.name]
        for part in (self.region, self.country):
            if part and part != parts[-1]:
                parts.append(part)
        return ", ".join(parts)

    def as_tool_result(self) -> dict[str, Any]:
        return {
            "full_name": self.full_name,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


def condition(code: int | None) -> str:
    """The words for a WMO weather code."""
    if code is None:
        return "Unknown"
    return _CONDITIONS.get(code, "Unknown")


def weekday(day: str) -> str:
    return _WEEKDAYS[date.fromisoformat(day).weekday()]


class OpenMeteo:
    """Asks Open-Meteo, once per call, and never again on a failure."""

    def __init__(
        self, transport: httpx.AsyncBaseTransport | None = None, timeout: float = 10.0
    ) -> None:
        self._transport = transport
        self._timeout = timeout

    async def find_place(self, name: str) -> Place | None:
        """The first match of Open-Meteo's place search, or None when nothing matches."""
        body = await self._get(
            PLACE_SEARCH_URL, {"name": name, "count": 1, "language": "en", "format": "json"}
        )
        results = body.get("results") or []
        if not results:
            return None
        first = results[0]
        return Place(
            name=first["name"],
            region=first.get("admin1"),
            country=first.get("country"),
            latitude=first["latitude"],
            longitude=first["longitude"],
        )

    async def forecast(self, latitude: float, longitude: float, units: Units) -> dict[str, Any]:
        """The conditions now and one row per day ahead."""
        body = await self._get(
            FORECAST_URL,
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "timezone": "auto",
                "forecast_days": FORECAST_DAYS,
                **_UNIT_PARAMS[units],
            },
        )
        try:
            current = body["current"]
            current_units = body["current_units"]
            daily = body["daily"]
            return {
                "units": {
                    "temperature": current_units["temperature_2m"],
                    "wind": current_units["wind_speed_10m"],
                    "chance_of_rain": "%",
                },
                "now": {
                    "time": current["time"],
                    "condition": condition(current["weather_code"]),
                    "temperature": current["temperature_2m"],
                    "feels_like": current["apparent_temperature"],
                    "wind": current["wind_speed_10m"],
                },
                "days": [
                    {
                        "date": day,
                        "weekday": weekday(day),
                        "condition": condition(daily["weather_code"][i]),
                        "high": daily["temperature_2m_max"][i],
                        "low": daily["temperature_2m_min"][i],
                        "chance_of_rain": daily["precipitation_probability_max"][i],
                    }
                    for i, day in enumerate(daily["time"])
                ],
                "credit": credit(),
            }
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise WeatherServiceError("Open-Meteo's forecast could not be read") from error

    async def hours(
        self, latitude: float, longitude: float, day: date, units: Units
    ) -> dict[str, Any]:
        """One day's hours, every third hour from midnight."""
        body = await self._get(
            FORECAST_URL,
            {
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "weather_code,temperature_2m,precipitation_probability",
                "timezone": "auto",
                "start_date": day.isoformat(),
                "end_date": day.isoformat(),
                **_UNIT_PARAMS[units],
            },
        )
        try:
            hourly = body["hourly"]
            hourly_units = body["hourly_units"]
            return {
                "date": day.isoformat(),
                "weekday": weekday(day.isoformat()),
                "units": {"temperature": hourly_units["temperature_2m"], "chance_of_rain": "%"},
                "hours": [
                    {
                        "time": time[-5:],
                        "condition": condition(hourly["weather_code"][i]),
                        "temperature": hourly["temperature_2m"][i],
                        "chance_of_rain": hourly["precipitation_probability"][i],
                    }
                    for i, time in enumerate(hourly["time"])
                    if i % HOUR_STEP == 0
                ],
                "credit": credit(),
            }
        except (KeyError, IndexError, TypeError) as error:
            raise WeatherServiceError("Open-Meteo's hours could not be read") from error

    async def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(
                transport=self._transport, timeout=self._timeout
            ) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise WeatherServiceError(f"Open-Meteo did not answer: {error}") from error
        if not isinstance(body, dict):
            raise WeatherServiceError("Open-Meteo answered something other than an object")
        return body


def credit() -> dict[str, str]:
    return {"text": CREDIT_TEXT, "url": CREDIT_URL}
