import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

import psutil

from csv_agent.execution.linux import linux_command

MAX_MEMORY = 1024 * 1024 * 1024
MAX_OUTPUT = 65536


def command() -> list[str]:
    args = [
        sys.executable, "-I", "-B", "-m", "csv_agent.execution.calculation",
    ]
    if sys.platform == "darwin":
        return args
    if sys.platform == "linux":
        return linux_command(args)
    raise RuntimeError(
        "Для расчётов на Windows запустите проект в WSL с bubblewrap."
    )


def wait_for_calculation(process: subprocess.Popen, timeout: int):
    deadline = time.monotonic() + timeout
    try:
        worker = psutil.Process(process.pid)
    except psutil.NoSuchProcess:
        process.wait()
        return
    while process.poll() is None:
        if time.monotonic() >= deadline:
            raise TimeoutError("Превышено время вычисления.")
        try:
            memory = worker.memory_info().rss
            if sys.platform == "linux":
                children = worker.children(recursive=True)
                memory += sum(child.memory_info().rss for child in children)
            if memory > MAX_MEMORY:
                raise RuntimeError("Превышен лимит памяти расчёта.")
        except psutil.NoSuchProcess:
            pass
        time.sleep(0.03)
    process.wait()


def run_calculation(path: Path, code: str, timeout: int) -> dict:
    """Передаёт код и CSV по stdin без пути к файлу и переменных сервера."""
    args = command()
    env = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    with (
        TemporaryDirectory() as work,
        TemporaryFile() as data,
        TemporaryFile() as output,
        TemporaryFile() as errors,
    ):
        data.write(json.dumps(code).encode() + b"\n")
        with path.open("rb") as source:
            shutil.copyfileobj(source, data)
        data.seek(0)
        with subprocess.Popen(
            args, cwd=work, env=env, stdin=data, stdout=output,
            stderr=errors, start_new_session=True,
        ) as process:
            try:
                wait_for_calculation(process, timeout)
            finally:
                if process.poll() is None:
                    process.kill()
        stream = errors if process.returncode else output
        stream.seek(0)
        text = stream.read(MAX_OUTPUT).decode("utf-8", "replace").strip()
    if process.returncode:
        message = text.splitlines()[-1] if text else "Процесс прерван."
        return {"result": "", "error": message[:1000]}
    return {"result": text, "error": ""}
