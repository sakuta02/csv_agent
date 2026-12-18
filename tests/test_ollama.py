import os
import re

import pytest

from csv_agent.graph import build_graph


@pytest.mark.ollama
@pytest.mark.skipif(os.getenv("RUN_OLLAMA") != "1", reason="Нужна Ollama")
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
def test_local_qwen(sales, question, expected):
    state = build_graph().invoke({"path": sales, "question": question})
    assert not state["error"], state["error"]
    for name, value in expected.items():
        assert re.search(rf"{name}\s+{value}\b", state["result"])
        assert str(value) in state["answer"]


@pytest.mark.ollama
@pytest.mark.skipif(os.getenv("RUN_OLLAMA") != "1", reason="Нужна Ollama")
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
