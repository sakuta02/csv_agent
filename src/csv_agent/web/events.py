import json

from csv_agent.state import AgentInput


def event(kind: str, **data) -> str:
    payload = json.dumps({"type": kind, **data}, ensure_ascii=False)
    return f"data: {payload}\n\n"


def stream_events(graph, inputs: AgentInput):
    """Показывает выполненные действия без внутренних сообщений модели."""
    yield event("status", text="Составляю план…")
    try:
        for update in graph.stream(inputs, stream_mode="updates"):
            if "planner" in update:
                yield event("status", text="Выбираю инструмент…")
            elif "agent" in update:
                call = update["agent"]["call"]
                if call:
                    yield event("running", name=call["name"])
                else:
                    yield event("status", text="Формулирую ответ…")
            elif "context_manager" in update:
                step = update["context_manager"]["steps"][-1]
                yield event("step", step=step)
            elif "final_answer" in update:
                result = update["final_answer"]
                if result["error"]:
                    yield event("error", text=result["error"])
                else:
                    yield event("answer", answer=result["answer"])
    except (RuntimeError, ValueError, OSError) as exc:
        yield event("error", text=str(exc))
