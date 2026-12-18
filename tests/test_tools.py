from unittest.mock import patch

import pytest
from ollama import Message

from csv_agent.context import history
from csv_agent.nodes.agent import select_tool
from csv_agent.nodes.tool_executor import run_tool, tool_executor
from csv_agent.state import AgentState, Call, Step
from csv_agent.tools.catalog import TOOLS
from csv_agent.tools.table import HANDLERS


def test_native_tool_selection():
    call = Call(name="get_unique_values", arguments={"column": "город"})
    message = Message.model_validate({
        "role": "assistant", "tool_calls": [{"function": call}],
    })
    with patch("csv_agent.nodes.agent.chat", return_value=message) as chat:
        assert select_tool([]) == call
    chat.assert_called_once_with([], TOOLS)
    assert {t.function.name for t in TOOLS if t.function} == set(HANDLERS)


@pytest.mark.parametrize(("name", "expected"), [
    ("get_schema", "Строк — 4, столбцов — 4"),
    ("get_statistics", "mean"),
    ("preview_data", "Казань"),
    ("check_missing_values", "количество"),
])
def test_table_tools(sales, name, expected):
    result = run_tool(sales, Call(name=name, arguments={}))
    assert not result["error"]
    assert expected in result["result"]


def test_invalid_tools_cannot_open_another_file(sales):
    for call in [
        Call(name="open", arguments={"path": "other.csv"}),
        Call(name="execute_python", arguments={"code": 12}),
    ]:
        with patch("subprocess.run") as run:
            result = tool_executor(AgentState(sales, "Вопрос", call=call))
        run.assert_not_called()
        assert result["error"]


def test_history_limits_output_but_keeps_all_steps():
    steps = [
        Step(name="get_schema", arguments={}, error="", result=str(i) * 4000)
        for i in range(10)
    ]
    messages = history(steps)
    assert len(messages) == 20
    for i, result in enumerate(messages[1::2]):
        assert result["content"].startswith(str(i))
        assert "сокращено" in result["content"]
        assert len(result["content"]) <= 750
    assert len(steps[0]["result"]) == 4000
