"""The data Florin writes itself in a live turn (a2uiverse task 23.7): the selects' options.

The model writes the surface, and the prompt asks it for `/currencies` as every currency
list_currencies returns. In a live sitting it wrote the pair it converted alone, and the selects
held two currencies. So the kit's `fill_data` hands every message here, and a currency list the
model wrote, at `/currencies` or inside the root or the createSurface, becomes the whole list
list_currencies last answered with. A message with no currency list is left as written.
"""

from __future__ import annotations

from app.surfaces import options
from app.tools import listed_currencies

_KEY = "currencies"
_PATH = "/" + _KEY


def fill_currencies(message: dict) -> dict:
    """`message` with the selects' options as list_currencies gave them."""
    currencies = listed_currencies()
    if not currencies:
        return message
    full = options(currencies)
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
