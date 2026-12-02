"""The card: the A2UI v1.0 entry naming the basic catalog, one A2A 1.0 interface on JSON-RPC,
and a first example that names a place."""

from support import A2UI_EXTENSION, BASIC_CATALOG_ID, CARD_URL, Agent


async def test_the_card_declares_a2ui_v1_0_in_the_basic_catalog() -> None:
    card = await Agent(script=[]).card()

    a2ui = [
        e for e in card["capabilities"]["extensions"] if e["uri"].startswith("https://a2ui.org/")
    ]
    assert a2ui == [
        {
            "uri": A2UI_EXTENSION,
            "description": "Provides agent driven UI using the A2UI JSON format.",
            "params": {"supportedCatalogIds": [BASIC_CATALOG_ID]},
        }
    ]
    assert card["capabilities"]["streaming"] is True


async def test_the_card_lists_one_json_rpc_interface_at_a2a_1_0() -> None:
    card = await Agent(script=[]).card()

    assert card["supportedInterfaces"] == [
        {"url": CARD_URL, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}
    ]
    for field in ("url", "protocolVersion", "preferredTransport", "additionalInterfaces"):
        assert field not in card
    assert "securitySchemes" not in card
    assert "securityRequirements" not in card


async def test_the_card_names_its_one_skill_with_a_place_in_its_first_example() -> None:
    card = await Agent(script=[]).card()

    assert card["name"] == "Weathervane"
    assert card["version"] == "0.2.0"
    [skill] = card["skills"]
    assert skill["name"] == "Weather forecast"
    assert skill["description"] == (
        "The weather right now and the forecast for the days ahead, for any place you name."
    )
    assert skill["examples"] == [
        "What's the weather in Seoul this week?",
        "Will it rain in Lisbon on Saturday?",
        "How warm is it in Nairobi right now?",
    ]
