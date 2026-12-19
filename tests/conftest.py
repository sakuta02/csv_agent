from pathlib import Path

import pytest

from csv_agent.nodes.tool_executor import run_tool
from csv_agent.state import Call


@pytest.fixture
def sales() -> Path:
    return Path(__file__).parents[1] / "examples" / "sales.csv"


@pytest.fixture
def orders() -> Path:
    return Path(__file__).parents[1] / "src/csv_agent/web/static/orders.csv"


@pytest.fixture
def calculate():
    def run(path, code):
        call = Call(name="execute_python", arguments={"code": code})
        output = run_tool(path, call)
        assert not output["error"], output["error"]
        return output["result"]

    return run
