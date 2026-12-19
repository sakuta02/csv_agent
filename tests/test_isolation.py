import socket

import pytest

from csv_agent.nodes.tool_executor import run_tool
from csv_agent.state import Call


def execute(path, code):
    call = Call(name="execute_python", arguments={"code": code})
    return run_tool(path, call)


@pytest.mark.parametrize("expression", [
    "pd.read_csv({path})",
    "open({path}).read()",
    "df.to_csv({path})",
])
def test_other_files_are_inaccessible(sales, tmp_path, expression):
    path = tmp_path / "private.csv"
    content = "secret\nprivate_value\n"
    path.write_text(content, encoding="utf-8")
    output = execute(sales, expression.format(path=repr(str(path))))
    assert output["error"]
    assert not output["result"]
    assert "private_value" not in str(output)
    assert path.read_text(encoding="utf-8") == content


def test_environment_is_not_inherited(sales, monkeypatch, calculate):
    monkeypatch.setenv("API_KEY", "private_value")
    code = 'import os\nresult = os.environ.get("API_KEY", "missing")'
    assert calculate(sales, code) == "missing"


def test_no_connection_to_host(sales):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        code = (
            "import socket\n"
            f"socket.create_connection({listener.getsockname()!r}, timeout=1)"
        )
        output = execute(sales, code)
    assert output["error"]
    assert not output["result"]


def test_new_process_is_blocked(sales):
    code = 'import subprocess\nresult = subprocess.run(["/usr/bin/true"])'
    output = execute(sales, code)
    assert output["error"]
    assert not output["result"]


def test_memory_limit_stops_worker(sales, monkeypatch):
    monkeypatch.setattr("csv_agent.execution.process.MAX_MEMORY", 1024)
    output = execute(sales, "df.head()")
    assert "памяти" in output["error"]
    assert not output["result"]
