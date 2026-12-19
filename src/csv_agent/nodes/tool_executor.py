import json
import subprocess
import sys
from pathlib import Path

from csv_agent.execution.process import run_calculation
from csv_agent.state import AgentState, Call
from csv_agent.tools.table import TOOL_NAMES

TIMEOUT = 15


def run_tool(path: Path, call: Call) -> dict:
    """Запускает инструмент с исходной таблицей в отдельном процессе."""
    if call["name"] == "execute_python":
        try:
            return run_calculation(path, call["arguments"]["code"], TIMEOUT)
        except (OSError, RuntimeError, KeyError) as exc:
            return {"result": "", "error": str(exc)}
    command = [
        sys.executable, "-I", "-m", "csv_agent.execution.worker", str(path),
    ]
    try:
        process = subprocess.run(
            command, input=json.dumps(call, ensure_ascii=False),
            capture_output=True, encoding="utf-8", timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"result": "", "error": "Превышено время вычисления."}
    if process.returncode:
        error = process.stderr.strip() or "Процесс вычисления прерван."
        return {"result": "", "error": error.splitlines()[-1][:1000]}
    return {"result": process.stdout.strip(), "error": ""}


def tool_executor(state: AgentState) -> dict:
    call = state.call
    if not call or call["name"] not in TOOL_NAMES:
        return {"result": "", "error": "Выбери инструмент из списка."}
    if not all(isinstance(v, str) for v in call["arguments"].values()):
        return {"result": "", "error": "Передай аргументы строками."}
    for step in state.steps:
        if (step["name"] == call["name"]
                and step["arguments"] == call["arguments"]):
            return {
                "result": "",
                "error": "Повтор вызова. Используй прошлый результат "
                         "или измени запрос.",
            }
    return run_tool(state.path, call)
