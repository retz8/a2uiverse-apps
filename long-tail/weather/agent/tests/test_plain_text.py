"""A caller offering no A2UI: the forecast arrives in plain text with the credit, and no A2UI
part is sent."""

import pytest
from replies import SEOUL
from support import Agent, calls_tool, says, text_part

_FORECAST_IN_WORDS = (
    "Seoul, South Korea: clear sky now, 6°C, feeling like 3°C.\n"
    "Tuesday: mainly clear, 12°C / 3°C, 0% chance of rain."
)


@pytest.mark.parametrize(
    ("extension", "capabilities"),
    [(False, False), (True, False), (False, True)],
    ids=["neither", "the extension alone", "the capabilities alone"],
)
async def test_a_caller_offering_no_a2ui_gets_the_forecast_in_words_with_the_credit(
    extension: bool, capabilities: bool
) -> None:
    agent = Agent(
        [
            calls_tool("find_place", name="Seoul"),
            calls_tool("get_forecast", latitude=SEOUL["latitude"], longitude=SEOUL["longitude"]),
            says(_FORECAST_IN_WORDS),
        ]
    )

    answer = await agent.ask(
        [text_part("What's the weather in Seoul?")],
        extension=extension,
        capabilities=capabilities,
    )

    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert [p for p in answer.parts() if "text" not in p] == []
    assert answer.texts() == [
        _FORECAST_IN_WORDS,
        "Weather data by Open-Meteo.com (https://open-meteo.com/)",
    ]
    system = agent.model.calls[0][0].content
    assert "<a2ui>" not in system


async def test_words_with_no_forecast_carry_no_credit() -> None:
    agent = Agent([says("Which place would you like the weather for?")])

    answer = await agent.ask([text_part("Will it rain?")], extension=False, capabilities=False)

    assert answer.texts() == ["Which place would you like the weather for?"]
