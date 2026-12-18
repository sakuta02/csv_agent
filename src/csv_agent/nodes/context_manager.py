from csv_agent.state import AgentState, Step

MAX_STEPS = 10
MAX_ERRORS = 3


def context_manager(state: AgentState) -> dict:
    """Добавляет аргументы и результат в историю только текущего вопроса."""
    if state.call is None:
        raise ValueError("Отсутствует вызов инструмента.")
    step = Step(
        name=state.call["name"],
        arguments=state.call["arguments"],
        result=state.result,
        error=state.error,
    )
    return {"steps": [*state.steps, step]}


def stop_reason(steps: list[Step]) -> str:
    recent = steps[-MAX_ERRORS:]
    if len(recent) == MAX_ERRORS and all(step["error"] for step in recent):
        return "Три ошибки подряд."
    if len(steps) >= MAX_STEPS:
        return "Достигнут лимит в 10 шагов."
    return ""
