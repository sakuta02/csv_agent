import os
from collections.abc import Callable

from httpx import HTTPError
from ollama import Client, Message, ResponseError, Tool

Model = Callable[[str, str], str]
MODEL_NAME = os.getenv("CSV_AGENT_MODEL", "qwen3:8b")


def chat(messages: list[dict], tools: list[Tool] | None = None) -> Message:
    client = Client(
        host="http://127.0.0.1:11434", timeout=120, trust_env=False,
    )
    try:
        response = client.chat(
            model=MODEL_NAME,
            messages=messages,
            tools=tools,
            think=False,
            options={"temperature": 0, "num_predict": 1024, "num_ctx": 8192},
        )
    except ConnectionError as exc:
        raise RuntimeError("Запустите Ollama командой ollama serve.") from exc
    except (ResponseError, HTTPError) as exc:
        raise RuntimeError(f"Ошибка Ollama ({MODEL_NAME}) — {exc}") from exc
    finally:
        client.close()
    return response.message


def ask(system: str, prompt: str) -> str:
    message = chat([
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ])
    text = (message.content or "").strip()
    if not text:
        raise RuntimeError("Модель вернула пустой ответ.")
    return text
