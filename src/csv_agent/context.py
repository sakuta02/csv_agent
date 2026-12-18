import json

from csv_agent.state import Step

BUDGET = 7500


def shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit - 15] + "… [сокращено]"


def history(steps: list[Step]) -> list[dict]:
    """Сохраняет пары вызовов и ответов, сокращая длинные значения."""
    messages = []
    limit = BUDGET // max(len(steps), 1)
    for step in steps:
        args = step["arguments"]
        if len(json.dumps(args, ensure_ascii=False)) > limit // 2:
            args = {"excerpt": shorten(str(args), limit // 2)}
        call = {"name": step["name"], "arguments": args}
        text = step["result"]
        if step["error"]:
            text = "Ошибка — " + step["error"]
        messages.append({
            "role": "assistant", "content": "",
            "tool_calls": [{"function": call}],
        })
        messages.append({
            "role": "tool", "tool_name": step["name"],
            "content": shorten(text, limit - len(str(args))),
        })
    return messages
