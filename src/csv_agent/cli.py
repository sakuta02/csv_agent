import argparse
from pathlib import Path

from csv_agent.graph import build_graph


def main() -> int:
    parser = argparse.ArgumentParser(description="Анализ CSV с помощью Qwen3")
    parser.add_argument("path", type=Path, help="Путь к CSV в UTF-8")
    parser.add_argument("question", help="Вопрос о данных")
    parser.add_argument("--verbose", action="store_true", help="План и код")
    args = parser.parse_args()
    try:
        state = build_graph().invoke({
            "path": args.path, "question": args.question,
        })
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Ошибка — {exc}\n")

    if args.verbose:
        print(f"План\n{state['plan']}\n")
        print(f"Код (попытка {state['attempts']})\n{state['code']}\n")
        if not state["error"]:
            print(f"Результат\n{state['result']}\n")
    if state["error"]:
        parser.exit(1, state["answer"] + "\n")
    print(state["answer"])
    return 0
