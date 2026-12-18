from unittest.mock import Mock

import pytest

from csv_agent.graph import build_graph


def test_successful_analysis(sales):
    model = Mock(side_effect=[
        "Сложить количество.",
        '```python\nresult = df["количество"].sum()\n```',
        "Продано 7 единиц.",
    ])
    graph = build_graph(model)
    steps = list(graph.stream({"path": sales, "question": "Сколько продано?"}))

    assert [next(iter(step)) for step in steps] == [
        "planner", "code_generator", "code_executor",
        "check_result", "final_answer",
    ]
    assert steps[-1]["final_answer"]["answer"] == "Продано 7 единиц."
    assert model.call_count == 3
    planner, generator, answer = model.call_args_list
    assert "количество" in planner.args[1]
    assert "Сложить количество." in generator.args[1]
    assert "Результат — 7" in answer.args[1]


def test_retry_includes_error_and_reloads_data(sales):
    wrong = 'df["цена"] = 0\nresult = df["стоимость"].max()'
    model = Mock(side_effect=[
        "Найти максимум.",
        wrong,
        'result = df["цена"].max()',
        "Максимальная цена — 200.",
    ])
    state = build_graph(model).invoke({
        "path": sales, "question": "Какая цена максимальная?",
    })

    assert state["attempts"] == 2
    assert state["error"] == ""
    assert state["result"] == "200"
    assert model.call_count == 4
    correction = model.call_args_list[2].args[1]
    assert wrong in correction
    assert "KeyError" in correction


def test_stops_after_three_failures(sales):
    model = Mock(side_effect=["План"] + ["result = 1 / 0"] * 3)
    state = build_graph(model).invoke({
        "path": sales, "question": "Вопрос",
    })

    assert model.call_count == 4
    assert state["attempts"] == 3
    assert "ZeroDivisionError" in state["answer"]
    assert state["result"] == ""


@pytest.mark.parametrize("contents", ["", "город,цена\n"])
def test_empty_csv_is_rejected_before_model_call(tmp_path, contents):
    path = tmp_path / "empty.csv"
    path.write_text(contents, encoding="utf-8")
    model = Mock()
    with pytest.raises(ValueError):
        build_graph(model).invoke({"path": path, "question": "Сколько строк?"})
    model.assert_not_called()


def test_blank_question(sales):
    model = Mock()
    with pytest.raises(ValueError, match="вопрос"):
        build_graph(model).invoke({"path": sales, "question": "  "})
    model.assert_not_called()
