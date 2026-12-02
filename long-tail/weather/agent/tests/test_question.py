"""A question: the answer arrives in a status update's message as A2UI parts that validate
against the basic catalog."""

import logging

import pytest
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.inference_formats import to_message_models
from a2ui.utils import validate_payload
from replies import FORECAST_SEOUL, SEOUL, WITHOUT_CREDIT
from support import Agent, calls_tool, says, text_part


def _forecast_script(answer: str) -> list:
    return [
        calls_tool("find_place", name="Seoul"),
        calls_tool("get_forecast", latitude=SEOUL["latitude"], longitude=SEOUL["longitude"]),
        says(answer),
    ]


async def test_a_question_is_answered_in_a2ui_in_status_update_messages() -> None:
    agent = Agent(_forecast_script(FORECAST_SEOUL))

    answer = await agent.ask([text_part("What's the weather in Seoul this week?")])

    assert answer.final_state == "TASK_STATE_COMPLETED"
    messages = answer.a2ui()
    assert messages, "no A2UI part was sent"
    assert messages[0]["version"] == "1.0"
    assert messages[0]["createSurface"]["surfaceId"] == "forecast_seoul"
    assert all(message["version"] == "1.0" for message in messages)
    validate_payload([BasicCatalog(ProtocolVersion.V1_0)], to_message_models(messages))
    assert answer.texts() == []
    assert answer.artifacts() == []


async def test_the_model_reads_open_meteo_through_the_two_tools() -> None:
    agent = Agent(_forecast_script(FORECAST_SEOUL))

    await agent.ask([text_part("What's the weather in Seoul this week?")])

    found, forecast = agent.model.calls[1][-1], agent.model.calls[2][-1]
    assert found.name == "find_place"
    assert '"full_name": "Seoul, South Korea"' in found.content
    assert forecast.name == "get_forecast"
    assert '"days"' in forecast.content
    assert '"url": "https://open-meteo.com/"' in forecast.content
    days = [r for r in agent.open_meteo.requests if r.url.params.get("daily")]
    assert days[0].url.params["forecast_days"] == "7"


async def test_the_system_prompt_carries_the_sdks_a2ui_instructions() -> None:
    agent = Agent(_forecast_script(FORECAST_SEOUL))

    await agent.ask([text_part("What's the weather in Seoul this week?")])

    system = agent.model.calls[0][0]
    assert system.type == "system"
    assert "A2UI Express" in system.content
    assert all(call[0].content == system.content for call in agent.model.calls)


async def test_a_surface_sent_without_the_credit_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    agent = Agent(_forecast_script(WITHOUT_CREDIT))

    with caplog.at_level(logging.WARNING, logger="weathervane"):
        answer = await agent.ask([text_part("What's the weather in Seoul?")])

    assert answer.final_state == "TASK_STATE_COMPLETED"
    assert "Surface forecast_seoul was sent without the Open-Meteo credit" in caplog.text


async def test_a_surface_with_the_credit_logs_nothing(caplog: pytest.LogCaptureFixture) -> None:
    agent = Agent(_forecast_script(FORECAST_SEOUL))

    with caplog.at_level(logging.WARNING, logger="weathervane"):
        await agent.ask([text_part("What's the weather in Seoul?")])

    assert "credit" not in caplog.text
