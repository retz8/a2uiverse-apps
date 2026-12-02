"""A rejected block, and a model call that fails: each ends the task as failed with one plain
sentence."""

from replies import REJECTED_BLOCK, SEOUL
from support import Agent, calls_tool, says, text_part

from weathervane.executor import MODEL_FAILED, REJECTED


async def test_a_rejected_block_ends_the_task_as_failed() -> None:
    agent = Agent(
        [
            calls_tool("find_place", name="Seoul"),
            calls_tool("get_forecast", latitude=SEOUL["latitude"], longitude=SEOUL["longitude"]),
            says(REJECTED_BLOCK),
        ]
    )

    answer = await agent.ask([text_part("What's the weather in Seoul?")])

    assert answer.final_state == "TASK_STATE_FAILED"
    assert answer.final_text == REJECTED
    assert REJECTED == "Sorry, the weather couldn't be shown this time."


async def test_a_failed_model_call_ends_the_task_as_failed() -> None:
    agent = Agent([RuntimeError("overloaded")])

    answer = await agent.ask([text_part("What's the weather in Seoul?")])

    assert answer.final_state == "TASK_STATE_FAILED"
    assert answer.final_text == MODEL_FAILED
    assert answer.a2ui() == []


async def test_a_refusal_ends_the_task_as_failed() -> None:
    refusal = says("")
    refusal.response_metadata = {"stop_reason": "refusal"}
    agent = Agent([refusal])

    answer = await agent.ask([text_part("What's the weather in Seoul?")])

    assert answer.final_state == "TASK_STATE_FAILED"
    assert answer.final_text == MODEL_FAILED
