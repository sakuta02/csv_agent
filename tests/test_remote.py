import json
from unittest.mock import patch

import httpx
import pytest

from csv_agent.context import history
from csv_agent.remote import api_messages, remote_chat
from csv_agent.state import Step
from csv_agent.tools.catalog import TOOLS


def test_api_history():
    step = Step(name="get_schema", arguments={}, result="4", error="")
    messages = api_messages(history([step, step]))
    assert messages[1]["tool_call_id"] == messages[0]["tool_calls"][0]["id"]
    assert messages[3]["tool_call_id"] != messages[1]["tool_call_id"]
    assert messages[1]["content"] == "4"


@pytest.fixture(autouse=True)
def config(monkeypatch):
    monkeypatch.setattr("csv_agent.remote.API_KEY", "dummy")
    monkeypatch.setattr("csv_agent.remote.BASE_URL", "https://example.org/v1")
    monkeypatch.setattr("csv_agent.remote.MODEL_NAME", "test-model")


def test_api_tool():
    args = {"column": "город"}
    function = {"name": "get_unique_values", "arguments": json.dumps(args)}
    message = {"tool_calls": [{"function": function}]}
    with patch("csv_agent.remote.httpx.post") as post:
        data = {"choices": [{"message": message}]}
        post.return_value.json.return_value = data
        result = remote_chat([], TOOLS)
    assert result.tool_calls
    assert result.tool_calls[0].function.arguments == args
    assert post.call_args.args[0] == "https://example.org/v1/chat/completions"
    headers = post.call_args.kwargs["headers"]
    assert headers["Authorization"] == "Bearer dummy"
    assert len(post.call_args.kwargs["json"]["tools"]) == 6


def test_api_error_does_not_expose_key():
    with patch("csv_agent.remote.httpx.post") as post:
        post.return_value = httpx.Response(
            401, text="dummy", request=httpx.Request("POST", "https://test"),
        )
        with pytest.raises(RuntimeError, match="401") as error:
            remote_chat([], None)
    assert "dummy" not in str(error.value)


def test_model_timeout():
    timeout = httpx.ReadTimeout("timeout")
    with patch("csv_agent.remote.httpx.post", side_effect=timeout):
        with pytest.raises(RuntimeError, match="4 минуты"):
            remote_chat([], None)
