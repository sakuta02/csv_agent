import os
import re

import pytest

from csv_agent.graph import build_graph
from csv_agent.web.dialogue import Question, Turn
from csv_agent.web.intent import needs_table


@pytest.mark.live_api
@pytest.mark.skipif(os.getenv("RUN_LIVE_API") != "1", reason="Нужен API")
@pytest.mark.parametrize(("question", "expected"), [
    (
        "Какова общая выручка по каждому городу? Умножь количество на цену.",
        {"Казань": 750, "Москва": 500},
    ),
    (
        "Какая средняя цена по каждому товару?",
        {"Кофе": 200, "Чай": 150},
    ),
])
def test_live_analysis(sales, question, expected):
    state = build_graph().invoke({"path": sales, "question": question})
    assert not state["error"], state["error"]
    for name, value in expected.items():
        assert re.search(rf"{name}\s+{value}\b", state["result"])
        assert str(value) in state["answer"]


@pytest.mark.live_api
@pytest.mark.skipif(os.getenv("RUN_LIVE_API") != "1", reason="Нужен API")
def test_multistep_orders(orders):
    question = (
        "Сначала узнай все статусы заказов, затем посчитай суммарное "
        "количество товаров только для заказов со статусом Оплачен."
    )
    state = build_graph().invoke({"path": orders, "question": question})
    steps = [step for step in state["steps"] if not step["error"]]
    assert len(steps) >= 2
    assert "Возврат" in steps[0]["result"]
    assert "22" in steps[-1]["result"]
    assert "22" in state["answer"]


@pytest.mark.live_api
@pytest.mark.skipif(os.getenv("RUN_LIVE_API") != "1", reason="Нужен API")
@pytest.mark.parametrize(("question", "expected"), [
    ("А в феврале?", True),
    ("Сделай предыдущий ответ короче", False),
    ("Что такое CSV?", False),
    ("Спасибо!", False),
])
def test_intent_with_history(question, expected):
    turn = Turn(
        question="Сколько заказов в январе?", answer="В январе 12 заказов.",
    )
    message = Question(question=question, history=[turn])
    assert needs_table(message.prompt()) is expected
