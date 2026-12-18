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
