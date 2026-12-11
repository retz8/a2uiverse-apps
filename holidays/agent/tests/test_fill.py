"""The country list Redletter fills itself (a2uiverse task 23.7): the select's options are every
country list_countries returned, whatever the model copied of them."""

from __future__ import annotations

from app.fill import fill_countries
from app.tools import STUB_TOOLS

ONE = [{"value": "ZA", "label": "South Africa"}]


def _listed() -> list[dict]:
    list_countries = next(tool for tool in STUB_TOOLS if tool.__name__ == "list_countries")
    countries = list_countries()["countries"]
    return [{"value": c["code"], "label": c["name"]} for c in countries]


def test_nothing_is_filled_before_list_countries_answers(monkeypatch):
    monkeypatch.setattr("app.tools._LISTED", {})
    message = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/countries", "value": ONE}}
    assert fill_countries(message) == message


def test_a_list_written_at_its_own_path_is_the_whole_list():
    full = _listed()
    assert len(full) > 1
    message = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/countries", "value": ONE}}
    assert fill_countries(message)["updateDataModel"]["value"] == full


def test_a_list_inside_the_root_or_the_create_is_the_whole_list_and_nothing_else_moves():
    full = _listed()
    root = {
        "version": "1.0",
        "updateDataModel": {"surfaceId": "s", "path": "/", "value": {"choice": "ZA", "countries": ONE}},
    }
    assert fill_countries(root)["updateDataModel"]["value"] == {"choice": "ZA", "countries": full}
    create = {
        "version": "1.0",
        "createSurface": {"surfaceId": "s", "catalogId": "c", "dataModel": {"choice": "ZA", "countries": ONE}},
    }
    filled = fill_countries(create)["createSurface"]
    assert filled["dataModel"] == {"choice": "ZA", "countries": full}
    assert filled["catalogId"] == "c"


def test_a_message_with_no_country_list_is_left_as_written():
    _listed()
    days = {"version": "1.0", "updateDataModel": {"surfaceId": "s", "path": "/days", "value": []}}
    assert fill_countries(days) == days
    components = {"version": "1.0", "updateComponents": {"surfaceId": "s", "components": []}}
    assert fill_countries(components) == components
