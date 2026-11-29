import pytest

from a2ui_agent_kit.catalog import catalog_context

from app.config import CONFIG

_ctx = catalog_context(CONFIG)


def test_catalog_path_points_at_sibling_package():
    path = _ctx.catalog_json_path()
    assert path.is_file()
    assert path.parts[-4:] == ("shop-a-catalog", "catalogs", "v1.0", "catalog.json")


def test_catalog_id_is_the_hosted_catalog_url():
    cid = _ctx.get_catalog().catalog_id
    assert cid == "https://github.com/retz8/a2uiverse-apps/blob/main/mocks/shop-a/shop-a-catalog/catalogs/v1.0/catalog.json"
    assert _ctx.supported_catalog_ids() == [cid]


def test_validate_accepts_a_known_good_text_update():
    payload = [
        {
            "version": "1.0",
            "updateComponents": {
                "surfaceId": "s1",
                "components": [{"id": "label", "component": "Text", "text": "ok"}],
            },
        }
    ]
    _ctx.validate_payload(payload)  # must not raise


def test_validate_rejects_a_value_its_property_does_not_take():
    payload = [
        {
            "version": "1.0",
            "updateComponents": {
                "surfaceId": "s1",
                "components": [
                    {"id": "label", "component": "Text", "text": "x", "variant": "sideways"}
                ],
            },
        }
    ]
    with pytest.raises(ValueError):
        _ctx.validate_payload(payload)
