"""The currency list Florin fills itself (a2uiverse task 23.7): the selects' options are every
currency list_currencies returned, whatever the model copied of them."""

from __future__ import annotations

from app.fill import fill_currencies
from app.surfaces import options
from app.tools import STUB_TOOLS

TWO = [{"value": "USD", "label": "USD · US Dollar"}, {"value": "ZAR", "label": "ZAR · South African Rand"}]


def _listed() -> list[dict]:
    list_currencies = next(tool for tool in STUB_TOOLS if tool.__name__ == "list_currencies")
    return options(list_currencies()["currencies"])


def test_nothing_is_filled_before_list_currencies_answers(monkeypatch):
    monkeypatch.setattr("app.tools._LISTED", {})
    message = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/currencies", "value": TWO}}
    assert fill_currencies(message) == message


def test_a_list_written_at_its_own_path_is_the_whole_list():
    full = _listed()
    assert len(full) > 2
    message = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/currencies", "value": TWO}}
    assert fill_currencies(message)["updateDataModel"]["value"] == full


def test_a_list_inside_the_root_or_the_create_is_the_whole_list_and_nothing_else_moves():
    full = _listed()
    root = {
        "version": "1.0",
        "updateDataModel": {"surfaceId": "s", "path": "/", "value": {"amount": 500, "currencies": TWO}},
    }
    assert fill_currencies(root)["updateDataModel"]["value"] == {"amount": 500, "currencies": full}
    create = {
        "version": "1.0",
        "createSurface": {"surfaceId": "s", "catalogId": "c", "dataModel": {"amount": 500, "currencies": TWO}},
    }
    filled = fill_currencies(create)["createSurface"]
    assert filled["dataModel"] == {"amount": 500, "currencies": full}
    assert filled["catalogId"] == "c"


def test_a_message_with_no_currency_list_is_left_as_written():
    _listed()
    rows = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/rows", "value": []}}
    assert fill_currencies(rows) == rows
    components = {"version": "1.0", "updateComponents": {"surfaceId": "s", "components": []}}
    assert fill_currencies(components) == components
