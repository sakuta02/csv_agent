from unittest.mock import Mock, patch

import pytest

from csv_agent.graph import build_graph
from csv_agent.state import Call


def python(code):
    return Call(name="execute_python", arguments={"code": code})


def test_successful_analysis(sales):
    model = Mock(side_effect=["Сложить количество.", "Продано 7 единиц."])
    choose = Mock(side_effect=[python('df["количество"].sum()'), None])
    graph = build_graph(model, choose)
    steps = list(graph.stream({"path": sales, "question": "Сколько продано?"}))

    assert [next(iter(step)) for step in steps] == [
        "planner", "agent", "tool_executor", "context_manager",
        "agent", "final_answer",
    ]
    assert steps[-1]["final_answer"]["answer"] == "Продано 7 единиц."
    assert "количество" in model.call_args_list[0].args[1]
    assert "Сложить количество." in str(choose.call_args_list[0])
    assert '"content": "7"' in model.call_args_list[1].args[1]


def test_decision_depends_on_tool_result(orders):
    model = Mock(side_effect=["Найти статусы и сумму.", "Продано 22."])

    def choose(messages):
        results = [m["content"] for m in messages if m["role"] == "tool"]
        if not results:
            args = {"column": "статус"}
            return Call(name="get_unique_values", arguments=args)
        assert "Возврат" in results[0]
        if len(results) == 1:
            return python('df[df["статус"] == "Оплачен"]["количество"].sum()')
        assert results[1] == "22"
        return None

    state = build_graph(model, choose).invoke({
        "path": orders,
        "question": "Какие статусы и сколько товаров оплачено?",
    })
    assert len(state["steps"]) == 2
    assert "Возврат" in model.call_args.args[1]
    assert "22" in model.call_args.args[1]


def test_retry_includes_error_and_reloads_data(sales):
    wrong = 'df["цена"] = 0\nresult = df["стоимость"].max()'
    model = Mock(side_effect=[
        "План", 'result = df["цена"].max()', "Максимальная цена — 200.",
    ])
    choose = Mock(side_effect=[python(wrong), None])
    state = build_graph(model, choose).invoke({
        "path": sales, "question": "Какая цена максимальная?",
    })
    assert len(state["steps"]) == 2
    assert state["error"] == ""
    assert state["result"] == "200"
    messages = choose.call_args_list[1].args[0]
    assert messages[2]["tool_calls"][0]["function"] == python(wrong)
    assert "KeyError" in model.call_args_list[1].args[1]
    assert "KeyError" in messages[3]["content"]


def test_stops_after_three_failures(sales):
    model = Mock(side_effect=["План", "result = 1/0", "result = 2/0"])
    choose = Mock(return_value=python("result = 0/0"))
    state = build_graph(model, choose).invoke({
        "path": sales, "question": "Вопрос",
    })
    assert model.call_count == 3
    assert len(state["steps"]) == 3
    assert "ZeroDivisionError" in state["answer"]
    assert state["result"] == ""


@pytest.mark.parametrize("call", [
    Call(name="get_schema", arguments={}),
    python("result = len(df)"),
])
def test_repeated_call_is_not_executed(sales, call):
    model = Mock(side_effect=["План", "4 строки"])
    choose = Mock(return_value=call)
    with patch("csv_agent.nodes.tool_executor.run_tool") as run:
        run.return_value = {"result": "4 строки", "error": ""}
        state = build_graph(model, choose).invoke({
            "path": sales, "question": "Сколько строк?",
        })
    run.assert_called_once()
    assert len(state["steps"]) == 1
    assert state["answer"] == "4 строки"
    assert not state["error"]
    assert model.call_count == 2


def test_iteration_limit_resets_errors_after_success(sales):
    calls = [
        Call(name="get_unique_values", arguments={"column": str(i)})
        for i in range(10)
    ]
    model = Mock(side_effect=["План", "Часть ответа"])
    with patch("csv_agent.nodes.tool_executor.run_tool") as run:
        run.side_effect = [
            {"result": "", "error": "Ошибка"},
            {"result": "", "error": "Ошибка"},
            {"result": "число", "error": ""},
        ] * 4
        state = build_graph(model, Mock(side_effect=calls)).invoke({
            "path": sales, "question": "Вопрос",
        })
    assert run.call_count == 10
    assert "лимит" in state["answer"]
    assert state["result"] == "число"


def test_cannot_invent_an_answer_without_results(sales):
    model = Mock(return_value="План")
    state = build_graph(model, Mock(return_value=None)).invoke({
        "path": sales, "question": "Вопрос",
    })
    assert state["error"]
    assert model.call_count == 1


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
