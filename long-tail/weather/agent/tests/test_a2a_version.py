"""A2A 1.0 alone: a caller on A2A 0.3 is answered with an error, the compatibility mode off."""

import uuid

from support import Agent


async def test_a_request_on_a2a_0_3_is_refused() -> None:
    agent = Agent(script=[])
    body = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "message/send",
        "params": {
            "message": {
                "kind": "message",
                "role": "user",
                "messageId": str(uuid.uuid4()),
                "parts": [{"kind": "text", "text": "What's the weather in Seoul?"}],
            }
        },
    }

    async with agent.client() as client:
        response = await client.post("/", json=body)

    assert "result" not in response.json()
    assert response.json()["error"]["code"] == -32601
    assert agent.model.calls == []
