"""The store's A2UI, built from the dataset — the one place a surface is composed.

Three surfaces, and the prose pins the two the wiring's refs address (decision 14):
`list` carries the products at `/items`, `policy` carries text and no array. The
drill-down replaces `list`'s root, so `/items` stops resolving on the surface the refs
already point at, and the back control restores it (decision 10). Neither instrument
creates a surface; both are updates to one that already exists.
"""

from __future__ import annotations

from a2ui_agent_kit.versions import A2UI_VERSION

from app import dataset
from app.card import STORE_BRAND

LIST_SURFACE = "list"
POLICY_SURFACE = "policy"


def _msg(op: str, payload: dict) -> dict:
    return {"version": A2UI_VERSION, op: payload}


def create(surface_id: str, catalog_id: str) -> dict:
    return _msg(
        "createSurface",
        {"surfaceId": surface_id, "catalogId": catalog_id, "sendDataModel": True},
    )


def data(surface_id: str, value: dict, path: str = "/") -> dict:
    return _msg("updateDataModel", {"surfaceId": surface_id, "path": path, "value": value})


def components(surface_id: str, tree: list[dict]) -> dict:
    return _msg("updateComponents", {"surfaceId": surface_id, "components": tree})


def list_tree() -> list[dict]:
    """The catalogue: a sortable list of rows, each row its own drill-down target."""
    return [
        {"id": "root", "component": "Card", "child": "body"},
        {"id": "body", "component": "Column", "children": ["title", "controls", "rows"]},
        {"id": "title", "component": "Text", "text": f"### {STORE_BRAND}"},
        {"id": "controls", "component": "Row", "children": ["sort_price", "sort_rating"]},
        {
            "id": "sort_price",
            "component": "Button",
            "variant": "borderless",
            "child": "sort_price_label",
            "action": {"event": {"name": "sort-by", "context": {"key": "price"}}},
        },
        {"id": "sort_price_label", "component": "Text", "text": "Price"},
        {
            "id": "sort_rating",
            "component": "Button",
            "variant": "borderless",
            "child": "sort_rating_label",
            "action": {"event": {"name": "sort-by", "context": {"key": "rating"}}},
        },
        {"id": "sort_rating_label", "component": "Text", "text": "Rating"},
        {"id": "rows", "component": "List", "children": {"path": "/items", "componentId": "row"}},
        {
            "id": "row",
            "component": "Button",
            "variant": "borderless",
            "child": "row_body",
            # The row's own id rides the event, so every row carries the same action
            # pointed at its own camera.
            "action": {"event": {"name": "open-camera", "context": {"cameraId": {"@path": "id"}}}},
        },
        {
            "id": "row_body",
            "component": "Row",
            "children": ["row_name", "row_price", "row_rating"],
        },
        {"id": "row_name", "component": "Text", "text": {"@path": "name"}},
        {"id": "row_price", "component": "Text", "text": {"@path": "price"}},
        {"id": "row_rating", "component": "Text", "variant": "caption", "text": {"@path": "rating"}},
    ]


def detail_tree() -> list[dict]:
    """The drill-down. Same surface, same root id: only the content changes."""
    return [
        {"id": "root", "component": "Card", "child": "body"},
        {
            "id": "body",
            "component": "Column",
            "children": ["detail_name", "detail_blurb", "detail_figures", "back"],
        },
        {
            "id": "detail_name",
            "component": "Text",
            "text": {"@call": "formatString", "args": {"value": "### ${/detail/name}"}},
        },
        {"id": "detail_blurb", "component": "Text", "text": {"@path": "/detail/blurb"}},
        {
            "id": "detail_figures",
            "component": "Row",
            "children": ["detail_price", "detail_rating"],
        },
        {"id": "detail_price", "component": "Text", "text": {"@path": "/detail/price"}},
        {
            "id": "detail_rating",
            "component": "Text",
            "variant": "caption",
            "text": {"@path": "/detail/rating"},
        },
        {
            "id": "back",
            "component": "Button",
            "variant": "primary",
            "child": "back_label",
            "action": {"event": {"name": "back-to-list", "context": {"from": "detail"}}},
        },
        {"id": "back_label", "component": "Text", "text": "Back to the list"},
    ]


def policy_tree() -> list[dict]:
    """Text and no array: the surface the Synthesizer must look at and reject."""
    return [
        {"id": "root", "component": "Card", "child": "body"},
        {"id": "body", "component": "Column", "children": ["policy_title", "policy_text"]},
        {"id": "policy_title", "component": "Text", "text": "### Shipping and returns"},
        {"id": "policy_text", "component": "Text", "text": {"@path": "/policy"}},
    ]


def paint_list(catalog_id: str, items: list[dict]) -> list[dict]:
    return [
        create(LIST_SURFACE, catalog_id),
        data(LIST_SURFACE, {"items": items}),
        components(LIST_SURFACE, list_tree()),
    ]


def paint_policy(catalog_id: str) -> list[dict]:
    return [
        create(POLICY_SURFACE, catalog_id),
        data(POLICY_SURFACE, {"policy": dataset.policy()}),
        components(POLICY_SURFACE, policy_tree()),
    ]


def show_detail(camera: dict, surface_id: str = LIST_SURFACE) -> list[dict]:
    """The drill-down instrument: the products array stops resolving, and comes back."""
    return [
        data(surface_id, {"detail": camera}),
        components(surface_id, detail_tree()),
    ]


def show_list(items: list[dict], surface_id: str = LIST_SURFACE) -> list[dict]:
    return [
        data(surface_id, {"items": items}),
        components(surface_id, list_tree()),
    ]


def reorder(items: list[dict], surface_id: str = LIST_SURFACE) -> list[dict]:
    """The reorder instrument: the same array, same length, different order — which is
    exactly what bumps the partition's generation."""
    return [data(surface_id, items, path="/items")]
