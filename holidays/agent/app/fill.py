"""The data Redletter writes itself in a live turn (a2uiverse task 23.7): the select's options.

The model writes the surface, and the prompt asks it for `/countries` as every country
list_countries returns. In a live sitting it wrote South Africa alone, and the select held one
country. So the kit's `fill_data` hands every message here, and a country list the model wrote,
at `/countries` or inside the root or the createSurface, becomes the whole list list_countries
last answered with. A message with no country list is left as written.
"""

from __future__ import annotations

from app.surfaces import options
from app.tools import listed_countries

_KEY = "countries"
_PATH = "/" + _KEY


def fill_countries(message: dict) -> dict:
    """`message` with the select's options as list_countries gave them."""
    countries = listed_countries()
    if not countries:
        return message
    full = options(countries)
    create = message.get("createSurface")
    if isinstance(create, dict):
        model = create.get("dataModel")
        if isinstance(model, dict) and _KEY in model:
            return {**message, "createSurface": {**create, "dataModel": {**model, _KEY: full}}}
        return message
    update = message.get("updateDataModel")
    if isinstance(update, dict):
        path = update.get("path") or "/"
        value = update.get("value")
        if path == _PATH:
            return {**message, "updateDataModel": {**update, "value": full}}
        if path == "/" and isinstance(value, dict) and _KEY in value:
            return {**message, "updateDataModel": {**update, "value": {**value, _KEY: full}}}
    return message
