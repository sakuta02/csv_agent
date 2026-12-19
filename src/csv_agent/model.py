from collections.abc import Callable

from httpx import HTTPError
from ollama import Client, Message, ResponseError, Tool

from csv_agent.remote import remote_chat
from csv_agent.settings import MODEL_NAME, PROVIDER

Model = Callable[[str, str], str]


def chat(messages: list[dict], tools: list[Tool] | None = None) -> Message:
    if PROVIDER == "openai":
        return remote_chat(messages, tools)
    if PROVIDER != "ollama":
        raise RuntimeError("MODEL_PROVIDER должен быть openai или ollama.")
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
