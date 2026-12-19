import json
import os
import re
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from csv_agent.graph import build_graph
from csv_agent.state import Call
from csv_agent.web.app import app


@pytest.fixture(name="client")
def web_client():
    with TestClient(app) as session, patch(
        "csv_agent.web.intent.ask", return_value="TABLE",
    ):
        yield session


def upload(session, data, name="data.csv"):
    response = session.post("/api/files", files={"file": (name, data)})
    assert response.status_code == 201
    return response.json()


def test_page_and_example(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Чат с данными" in response.text
    assert 'id="chats"' in response.text
    assert 'id="model"' not in response.text
    assert 'id="attach"' not in response.text
    assert 'id="md"' not in response.text
    for name in ("app.js", "api.js", "view.js", "chat.css", "layout.css"):
        assert client.get("/static/" + name).status_code == 200
    data = client.get("/static/orders.csv").content
    info = upload(client, data)
    assert info["rows"] == 12
    assert len(info["preview"]) == 10
    assert len(info["columns"]) == 8
    assert info["preview"][3][-1] == "Скидка\nпо карте"
    assert info["preview"][1][-1] == ""


def test_page_uses_one_version_for_styles_and_js(client):
    page = client.get("/")
    assert page.headers["cache-control"] == "no-store"
    paths = re.findall(r'(?:href|src)="(/ui/[^"]+)"', page.text)
    prefixes = {path.rsplit("/", 1)[0] for path in paths}
    assert len(prefixes) == 1
    prefix = prefixes.pop()
    assert f"{prefix}/layout.css" in paths
    assert f"{prefix}/app.js" in paths
    for path in paths:
        assert client.get(path).status_code == 200
    script = client.get(f"{prefix}/app.js").text
    imports = re.findall(r'from "\./([^"]+)"', script)
    assert "chats.js" in imports
    for name in imports:
        response = client.get(f"{prefix}/{name}")
        assert response.status_code == 200
        assert "javascript" in response.headers["content-type"]


def test_two_questions_use_file_without_history(client, sales):
    model = Mock(side_effect=["План А", "Ответ А", "План Б", "Ответ Б"])
    choose = Mock(side_effect=[
        Call(name="execute_python", arguments={"code": 'df["цена"].sum()'}),
        None,
        Call(name="execute_python",
             arguments={"code": 'df["количество"].sum()'}),
        None,
    ])
    app.state.graph = build_graph(model, choose)
    key = upload(client, sales.read_bytes())["file_id"]
    for label, amount in [("А", "700"), ("Б", "7")]:
        body = {"file_id": key, "question": f"Вопрос {label}"}
        reply = client.post("/api/chat", json=body)
        assert reply.status_code == 200
        assert reply.json()["result"] == amount
        assert reply.json()["answer"] == f"Ответ {label}"

    assert model.call_count == choose.call_count == 4
    second = model.call_args_list[2:] + choose.call_args_list[2:]
    for call in second:
        prompt = str(call.args)
        assert "Вопрос Б" in prompt
        for previous in ("План А", "Ответ А", "Вопрос А", 'df["цена"]', "700"):
            assert previous not in prompt
    assert "Москва" in model.call_args_list[2].args[1]


def test_files_are_independent(client):
    first = upload(client, b"value\n12\n", "../same.csv")
    second = upload(client, b"value\n5\n", "../same.csv")
    assert first["file_id"] != second["file_id"]
    assert first["name"] == "same.csv"
    url = "/api/files/" + first["file_id"]
    assert client.get(url).json()["preview"] == [["12"]]
    assert client.delete("/api/files/" + first["file_id"]).status_code == 204
    assert client.get(url).status_code == 404
    data = {"question": "Сумма", "file_id": first["file_id"]}
    assert client.post("/api/chat", json=data).status_code == 404

    model = Mock(side_effect=["План", "5"])
    call = Call(name="execute_python", arguments={"code": 'df["value"].sum()'})
    app.state.graph = build_graph(model, Mock(side_effect=[call, None]))
    data["file_id"] = second["file_id"]
    assert client.post("/api/chat", json=data).json()["result"] == "5"


@pytest.mark.parametrize(("name", "content", "status"), [
    ("text.txt", b"a\n1", 415),
    ("bad.csv", b"a,b\n1,2\n3,4,5", 422),
    ("bad.csv", b"a,b\n1,2,3", 422),
    ("bad.csv", b"a\n\xff", 422),
    ("bad.csv", b"a\n\x00", 422),
    ("empty.csv", b"a,b\n", 422),
    ("empty.csv", b"", 422),
])
def test_bad_files_are_removed(client, name, content, status):
    reply = client.post("/api/files", files={"file": (name, content)})
    assert reply.status_code == status
    assert not list(app.state.directory.iterdir())


def test_large_file(client):
    with patch("csv_agent.web.files.MAX_SIZE", 4):
        response = client.post(
            "/api/files", files={"file": ("sample.csv", b"a\n123")},
        )
    assert response.status_code == 413


def test_expired_upload(client):
    key = upload(client, b"a\n1")["file_id"]
    path = app.state.directory / f"{key}.csv"
    os.utime(path, (0, 0))
    data = {"file_id": key, "question": "Сколько строк?"}
    assert client.post("/api/chat", json=data).status_code == 404
    assert not path.exists()


def test_chat_rejects_paths_and_invalid_history(client):
    data = {"file_id": str(uuid4()), "question": "Сумма"}
    assert client.post("/api/chat", json=data).status_code == 404
    for update in [
        {"question": " "}, {"file_id": "../../data.csv"},
        {"history": ["Вопрос"]}, {"question": "x" * 2001},
    ]:
        assert client.post("/api/chat", json=data | update).status_code == 422


def test_unavailable_model(client):
    key = upload(client, b"a\n1")["file_id"]
    app.state.graph = Mock()
    app.state.graph.invoke.side_effect = RuntimeError("Отключена Ollama")
    data = {"file_id": key, "question": "Сколько строк?"}
    assert client.post("/api/chat", json=data).status_code == 503


def test_stream_reports_steps_before_answer(client):
    key = upload(client, b"a\n1\n2")["file_id"]
    calls = [
        Call(name="get_schema", arguments={}),
        Call(name="check_missing_values", arguments={}),
        None,
    ]
    app.state.graph = build_graph(
        Mock(side_effect=["План", "Итог"]), Mock(side_effect=calls),
    )
    body = {"file_id": key, "question": "Строки и пропуски"}
    response = client.post("/api/chat/stream", json=body)
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line[6:]) for line in response.text.splitlines() if line
    ]
    steps = [e["step"] for e in events if e["type"] == "step"]
    assert [s["name"] for s in steps] == ["get_schema", "check_missing_values"]
    assert all(s["result"] for s in steps)
    assert events[-1] == {"type": "answer", "answer": "Итог"}
    assert "План" not in response.text
