"""A place not found, and Open-Meteo unreachable: each is answered in words."""

import json

from support import Agent, OpenMeteoStub, calls_tool, says, text_part


async def test_a_place_not_found_is_answered_in_words() -> None:
    reply = "I couldn't find a place called Atlantis Under The Sea. Which place do you mean?"
    agent = Agent([calls_tool("find_place", name="Atlantis Under The Sea"), says(reply)])

    answer = await agent.ask([text_part("Weather in Atlantis Under The Sea?")])

    result = json.loads(agent.model.calls[1][-1].content)
    assert result == {"error": "No place called 'Atlantis Under The Sea' was found."}
    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert answer.texts() == [reply]
    assert answer.a2ui() == []


async def test_open_meteo_unreachable_is_answered_in_words() -> None:
    reply = "The weather service could not be reached right now."
    agent = Agent(
        [calls_tool("find_place", name="Seoul"), says(reply)],
        OpenMeteoStub(reachable=False),
    )

    answer = await agent.ask([text_part("What's the weather in Seoul?")])

    result = json.loads(agent.model.calls[1][-1].content)
    assert result == {"error": "The weather service could not be reached."}
    assert len(agent.open_meteo.requests) == 1
    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert answer.texts() == [reply]
    assert answer.a2ui() == []


async def test_a_message_with_nothing_in_it_asks_for_a_place() -> None:
    agent = Agent([])

    answer = await agent.ask([text_part("   ")])

    assert answer.texts() == ["Which place would you like the weather for?"]
    assert agent.model.calls == []
