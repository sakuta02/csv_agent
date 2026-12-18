from collections.abc import Callable

from httpx import HTTPError
from ollama import Client, ResponseError

Model = Callable[[str, str], str]
MODEL_NAME = "qwen3:8b"


def ask(system: str, prompt: str) -> str:
    client = Client(
        host="http://127.0.0.1:11434", timeout=120, trust_env=False,
    )
    try:
        response = client.chat(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            think=False,
            options={"temperature": 0, "num_predict": 1024},
        )
    except ConnectionError as exc:
        raise RuntimeError("Запустите Ollama командой ollama serve.") from exc
    except (ResponseError, HTTPError) as exc:
        raise RuntimeError(f"Ошибка Ollama ({MODEL_NAME}) — {exc}") from exc
    finally:
        client.close()

    text = (response.message.content or "").strip()
    if not text:
        raise RuntimeError("Модель вернула пустой ответ.")
    return text
