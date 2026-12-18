import os
import re

import pytest
from fastapi.testclient import TestClient

from csv_agent.dataset import read_csv
from csv_agent.execution.interpreter import Interpreter
from csv_agent.web.app import app


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_quoted_fields_bom_and_decimal_comma(tmp_path, delimiter):
    path = tmp_path / "table.csv"
    lines = [
        ["товар", "цена", "описание"],
        ['"Чай, сорт А"', '"1 234,50"', '"Знак ""плюс""; |\t\nвторая строка"'],
        ["Кофе", '"2\u00a0000,25"', ""],
        ["Сок", "", '"200,00 ₽"'],
    ]
    text = "\r\n".join(delimiter.join(row) for row in lines)
    path.write_text(text, encoding="utf-8-sig")
    frame = read_csv(path)
    assert frame.shape == (3, 3)
    assert frame.iloc[0, 0] == "Чай, сорт А"
    assert frame["цена"].to_numpy().tolist()[:2] == [1234.5, 2000.25]
    assert frame["цена"].isna().to_numpy().sum() == 1
    assert frame.iloc[2, 2] == "200,00 ₽"


def test_monthly_totals_after_deduplication(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text(
        "id;date;team;amount;discount\n"
        "1;31.01.2026;A;100,00;0,2\n"
        "1;31.01.2026;A;100,00;0,2\n"
        "2;01.02.2026;A;25,50;\n"
        "3;01.02.2026;B;300,00;0,1\n"
        "4;02.02.2026;A;10,00;0,5\n",
        encoding="utf-8",
    )
    code = """
df = df.drop_duplicates(subset=["id"])
df["month"] = pd.to_datetime(df["date"], format="%d.%m.%Y").dt.month
df["total"] = df["amount"] * (1 - df["discount"].fillna(0))
result = df.groupby(["team", "month"])["total"].sum()
"""
    result = Interpreter(read_csv(path)).run(code)
    assert result.to_dict() == {("A", 1): 80, ("A", 2): 30.5, ("B", 2): 270}


@pytest.mark.ollama
@pytest.mark.skipif(os.getenv("RUN_OLLAMA") != "1", reason="Нужна Ollama")
def test_orders_through_fastapi(orders):
    question = (
        "Посчитай выручку по городам за январь 2026 года только для заказов "
        "со статусом Оплачен. Выручка равна произведению количества и цены."
    )
    with TestClient(app) as session:
        files = {"file": (orders.name, orders.read_bytes())}
        key = session.post("/api/files", files=files).json()["file_id"]
        body = {"file_id": key, "question": question}
        reply = session.post("/api/chat", json=body)
    assert reply.status_code == 200, reply.text
    result = reply.json()["result"]
    assert re.search(r"Казань\s+1070\.5", result)
    assert re.search(r"Москва\s+1061\.5", result)
    assert re.search(r"Тула\s+1402\b", result)
    assert "NaN" not in result
