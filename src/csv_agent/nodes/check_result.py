from typing import Literal

from langgraph.types import Command

from csv_agent.state import AgentState

MAX_ATTEMPTS = 3


def check_result(
    state: AgentState,
) -> Command[Literal["code_generator", "final_answer", "__end__"]]:
    """Направляет граф к ответу, повторной генерации или остановке."""
    if not state.error:
        return Command(goto="final_answer")
    if state.attempts < MAX_ATTEMPTS:
        return Command(goto="code_generator")
    message = (
        f"Расчёт не удался за {state.attempts} попытки. "
        f"Последняя ошибка — {state.error}"
    )
    return Command(goto="__end__", update={"answer": message})
