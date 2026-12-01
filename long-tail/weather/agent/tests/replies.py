"""The model's scripted answers: A2UI written in the SDK's Express format, as the prompt asks."""

from __future__ import annotations

SEOUL = {"full_name": "Seoul, South Korea", "latitude": 37.566, "longitude": 126.9784}

FORECAST_SEOUL = """<a2ui>
surface("forecast_seoul")
$/place = {name: "Seoul, South Korea", latitude: 37.566, longitude: 126.9784, units: "metric"}
$/headline = "Clear and mild tonight, with rain on Thursday"
$/now = {condition: "Clear sky", temperature: "6°C", feelsLike: "3°C", wind: "4 km/h"}
$/days = [{date: "2026-12-01", label: "Tuesday 1 December", condition: "Mainly clear", range: \
"12°C / 3°C", rain: "0%"}, {date: "2026-12-03", label: "Thursday 3 December", condition: \
"Slight rain", range: "11°C / 3°C", rain: "96%"}]
root = Card(body)
body = Column([heading, headline, now, days, credit])
heading = Text(formatString("## ${/place/name}"))
headline = Text($/headline)
now = Text(formatString("Now: ${/now/condition}, ${/now/temperature}, feels like \
${/now/feelsLike}, wind ${/now/wind}"))
days = List(_template($/days, dayButton))
dayButton = Button(dayLabel, "borderless", Event("show_day", {place: $/place/name, latitude: \
$/place/latitude, longitude: $/place/longitude, units: $/place/units, date: $date}))
dayLabel = Text(formatString("${label}: ${condition}, ${range}, ${rain} chance of rain"))
credit = Button(creditLabel, "borderless", openUrl("https://open-meteo.com/"))
creditLabel = Text("Weather data by Open-Meteo.com")
</a2ui>""".replace("\\\n", "")

HOURS_SEOUL = """<a2ui>
surface("hours_seoul_2026_12_03")
$/heading = "Seoul, South Korea: Thursday 3 December"
$/hours = [{time: "00:00", condition: "Overcast", temperature: "4°C", rain: "35%"}, {time: \
"03:00", condition: "Slight rain", temperature: "4°C", rain: "80%"}]
root = Card(body)
body = Column([heading, hours, credit])
heading = Text(formatString("## ${/heading}"))
hours = List(_template($/hours, hourRow))
hourRow = Text(formatString("${time}: ${condition}, ${temperature}, ${rain} chance of rain"))
credit = Button(creditLabel, "borderless", openUrl("https://open-meteo.com/"))
creditLabel = Text("Weather data by Open-Meteo.com")
</a2ui>""".replace("\\\n", "")

WITHOUT_CREDIT = """<a2ui>
surface("forecast_seoul")
root = Card(body)
body = Text("Seoul, South Korea: clear sky, 6°C")
</a2ui>"""

REJECTED_BLOCK = """<a2ui>
surface("forecast_seoul")
root = Card(body)
body = Barometer("Seoul, South Korea")
</a2ui>"""

PRESS_SEOUL_THURSDAY = {
    "name": "show_day",
    "surfaceId": "forecast_seoul",
    "sourceComponentId": "dayButton",
    "timestamp": "2026-12-01T10:30:00.000Z",
    "context": {
        "place": "Seoul, South Korea",
        "latitude": 37.566,
        "longitude": 126.9784,
        "units": "metric",
        "date": "2026-12-03",
    },
}
