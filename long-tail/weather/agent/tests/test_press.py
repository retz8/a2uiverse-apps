"""A press: a day's action reaches the graph and gets an answer."""

import json

from replies import FORECAST_SEOUL, HOURS_SEOUL, PRESS_SEOUL_THURSDAY, SEOUL
from support import Agent, calls_tool, press_part, says, text_part

_HOURS = [
    calls_tool(
        "get_forecast",
        latitude=SEOUL["latitude"],
        longitude=SEOUL["longitude"],
        units="metric",
        day="2026-12-03",
    ),
    says(HOURS_SEOUL),
]


async def test_a_press_is_the_next_turn_of_the_conversation() -> None:
    agent = Agent(
        [
            calls_tool("find_place", name="Seoul"),
            calls_tool("get_forecast", latitude=SEOUL["latitude"], longitude=SEOUL["longitude"]),
            says(FORECAST_SEOUL),
            *_HOURS,
        ]
    )
    question = await agent.ask([text_part("What's the weather in Seoul this week?")])

    answer = await agent.ask([press_part(PRESS_SEOUL_THURSDAY)], context_id=question.context_id)

    press_call = agent.model.calls[3]
    asked = [m.content for m in press_call if m.type == "human"]
    assert asked[0] == "What's the weather in Seoul this week?"
    action = json.loads(asked[-1])
    assert action["version"] == "1.0"
    assert action["action"]["name"] == "show_day"
    assert action["action"]["context"]["date"] == "2026-12-03"
    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert answer.a2ui()[0]["createSurface"]["surfaceId"] == "hours_seoul_2026_12_03"


async def test_a_press_is_answered_with_no_conversation_before_it() -> None:
    agent = Agent(list(_HOURS))

    answer = await agent.ask([press_part(PRESS_SEOUL_THURSDAY)])

    action = json.loads(agent.model.calls[0][-1].content)
    assert action["action"]["context"]["place"] == "Seoul, South Korea"
    hours = [r for r in agent.open_meteo.requests if "start_date" in r.url.params]
    assert hours[0].url.params["start_date"] == "2026-12-03"
    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert [m for m in answer.a2ui() if "createSurface" in m]
