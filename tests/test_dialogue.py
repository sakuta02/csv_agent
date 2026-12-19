import json
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from csv_agent.graph import build_graph
from csv_agent.state import Call
from csv_agent.web.app import app
from csv_agent.web.dialogue import Question
from csv_agent.web.intent import CLASSIFIER, CONVERSATION


@pytest.fixture(name="client")
def web_client():
    with TestClient(app) as session:
        app.state.graph = Mock()
        yield session


@pytest.mark.parametrize("endpoint", ["/api/chat", "/api/chat/stream"])
@pytest.mark.parametrize("has_file", [False, True])
def test_conversation_skips_graph(client, endpoint, has_file):
    body = {
        "question": "Как меня зовут?",
        "history": [{"question": "Я Лена", "answer": "Привет, Лена!"}],
    }
    if has_file:
        files = {"file": ("sample.csv", b"name\nprivate_value")}
        body["file_id"] = client.post("/api/files", files=files).json()[
            "file_id"
        ]
    with patch(
        "csv_agent.web.intent.ask", side_effect=["chat", "**Лена**"],
    ) as ask:
        response = client.post(endpoint, json=body)
    assert response.status_code == 200
    if endpoint.endswith("stream"):
        assert json.loads(response.text[6:]) == {
            "type": "answer", "answer": "**Лена**",
        }
    else:
        assert response.json() == {
            "answer": "**Лена**", "steps": [], "result": "", "code": "",
        }
    assert not app.state.graph.mock_calls
    assert [call.args[0] for call in ask.call_args_list] == [
        CLASSIFIER, CONVERSATION,
    ]
    status = "CSV прикреплён к чату." if has_file else "CSV не прикреплён."
    assert ask.call_args.args[1].startswith(status)
    for call in ask.call_args_list:
        prompt = call.args[1]
        assert "Я Лена" in prompt and "Привет, Лена!" in prompt
        assert prompt.endswith(body["question"])
        assert "private_value" not in prompt


def test_table_without_file_requests_upload(client):
    with patch("csv_agent.web.intent.ask", return_value="TABLE"):
        reply = client.post("/api/chat", json={"question": "Сколько строк?"})
    assert "Загрузите CSV" in reply.json()["answer"]
    assert not app.state.graph.mock_calls


def sum_call(column):
    code = f'df["{column}"].sum()'
    return Call(name="execute_python", arguments={"code": code})


def test_followup_only_receives_final_turn(client, sales):
    files = {"file": (sales.name, sales.read_bytes())}
    key = client.post("/api/files", files=files).json()["file_id"]
    model = Mock(side_effect=["Старый план", "Семьсот", "План Б", "Семь"])
    choose = Mock(side_effect=[
        sum_call("цена"), None, sum_call("количество"), None,
    ])
    app.state.graph = build_graph(model, choose)
    body = {"file_id": key, "question": "Сумма цен?"}
    with patch("csv_agent.web.intent.ask", return_value="TABLE") as ask:
        first = client.post("/api/chat", json=body).json()
        assert first["result"] == "700"
        turn = {"question": body["question"], "answer": first["answer"]}
        body.update(question="А количества?", history=[turn])
        second = client.post("/api/chat/stream", json=body)
    assert "Семь" in second.text
    calls = [ask.call_args] + model.call_args_list[2:]
    calls += choose.call_args_list[2:]
    for call in calls:
        prompt = str(call.args)
        for text in ("Сумма цен?", "Семьсот", "А количества?"):
            assert text in prompt
        for text in ("Старый план", 'df["цена"]', "700"):
            assert text not in prompt


@pytest.mark.parametrize("field", [
    "steps", "tool_calls", "code", "result", "role",
])
def test_rejects_intermediate_fields(client, field):
    turn = {"question": "А", "answer": "Б", field: "вызов"}
    body = {"question": "В", "history": [turn]}
    assert client.post("/api/chat", json=body).status_code == 422


def test_model_receives_entire_chat():
    turns = [
        {"question": f"Вопрос {index}", "answer": "А" * 1000}
        for index in range(20)
    ]
    message = Question.model_validate({"question": "Ещё?", "history": turns})
    prompt = message.prompt()
    assert prompt.count("Пользователь —") == 20
    assert prompt.count("А" * 1000) == 20
    assert prompt.index("Вопрос 0") < prompt.index("Вопрос 19")
    assert prompt.endswith("Ещё?")


def test_invalid_intent_does_not_start_graph(client):
    with patch("csv_agent.web.intent.ask", return_value="unknown"):
        body = {"question": "Привет", "file_id": str(uuid4())}
        assert client.post("/api/chat/stream", json=body).status_code == 503
    assert not app.state.graph.mock_calls
