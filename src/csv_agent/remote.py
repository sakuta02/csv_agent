import json

import httpx
from ollama import Message, Tool

from csv_agent.settings import API_KEY, BASE_URL, MODEL_NAME


def api_messages(messages: list[dict]) -> list[dict]:
    """Связывает результат с вызовом через tool_call_id."""
    output = []
    call_id = ""
    for index, message in enumerate(messages):
        if message.get("tool_calls"):
            call_id = f"call_{index}"
            function = message["tool_calls"][0]["function"]
            call = {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": function["name"],
                    "arguments": json.dumps(function["arguments"],
                                            ensure_ascii=False),
                },
            }
            output.append({"role": "assistant", "tool_calls": [call]})
        elif message["role"] == "tool":
            output.append({
                "role": "tool", "tool_call_id": call_id,
                "content": message["content"],
            })
        else:
            output.append(message)
    return output


def decode_message(data: dict) -> Message:
    try:
        message = data["choices"][0]["message"]
        calls = []
        for call in message.get("tool_calls") or []:
            function = call["function"]
            args = function["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            calls.append({"function": {
                "name": function["name"], "arguments": args,
            }})
        return Message.model_validate({
            "role": "assistant", "content": message.get("content"),
            "tool_calls": calls,
        })
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise RuntimeError("Неверный формат ответа модели.") from None


def remote_chat(messages: list[dict], tools: list[Tool] | None) -> Message:
    if not API_KEY or not MODEL_NAME or not BASE_URL.startswith("https://"):
        raise RuntimeError("Проверьте API_KEY, MODEL_NAME и BASE_URL в .env.")
    payload = {"model": MODEL_NAME, "messages": api_messages(messages)}
    if tools:
        payload["tools"] = [t.model_dump(exclude_none=True) for t in tools]
    try:
        response = httpx.post(
            f"{BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json=payload, timeout=httpx.Timeout(30, read=240), trust_env=False,
        )
        response.raise_for_status()
        return decode_message(response.json())
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise RuntimeError(f"Ошибка API модели — HTTP {status}.") from None
    except httpx.ReadTimeout:
        raise RuntimeError(
            "Модель не ответила за 4 минуты. Повторите запрос позже."
        ) from None
    except (httpx.HTTPError, ValueError):
        raise RuntimeError("API модели не ответил.") from None
