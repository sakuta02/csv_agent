import subprocess
import sys

from csv_agent.state import AgentState

TIMEOUT = 15


def code_executor(state: AgentState) -> dict:
    """Запускает каждую попытку с исходной таблицей в новом процессе."""
    command = [
        sys.executable, "-I", "-m", "csv_agent.execution.worker",
        str(state.path),
    ]
    try:
        process = subprocess.run(
            command, input=state.code, capture_output=True,
            encoding="utf-8", timeout=TIMEOUT, check=False,
        )
    except subprocess.TimeoutExpired:
        return {"result": "", "error": "Превышено время вычисления."}
    if process.returncode:
        error = process.stderr.strip() or "Процесс вычисления прерван."
        return {"result": "", "error": error.splitlines()[-1][:1000]}
    return {"result": process.stdout.strip(), "error": ""}
