from subprocess import TimeoutExpired
from unittest.mock import patch

import pytest

from csv_agent.dataset import read_csv
from csv_agent.execution.interpreter import Interpreter
from csv_agent.nodes.code_executor import code_executor
from csv_agent.state import AgentState


def test_revenue_by_city(sales):
    code = (
        'df["сумма"] = df["количество"] * df["цена"]\n'
        'result = df.groupby("город")["сумма"].sum()'
    )
    result = Interpreter(read_csv(sales)).run(code)
    assert result.to_dict() == {"Казань": 750, "Москва": 500}


def test_filter_and_average(sales):
    code = (
        'rows = df[(df["город"] == "Казань") & (df["цена"] > 100)]\n'
        'result = round(rows["цена"].mean(), 2)'
    )
    assert Interpreter(read_csv(sales)).run(code) == 175


def test_dates_and_missing_values(tmp_path):
    path = tmp_path / "records.csv"
    data = "date;value\n2026-01-02;5\n2026-01-03;\n"
    path.write_text(data, encoding="utf-8")
    code = (
        'month = pd.to_datetime(df["date"]).dt.month\n'
        'result = df["value"].fillna(0).groupby(month).mean()'
    )
    assert Interpreter(read_csv(path)).run(code).to_dict() == {1: 2.5}


@pytest.mark.parametrize("code", [
    "import os",
    'result = open("secret")',
    'result = pd.read_csv("another.csv")',
    'df.to_csv("output.csv")',
    'result = df.eval("1+1")',
    "result = df.__class__",
    "while True: pass",
    "value = 42",
])
def test_unsupported_code(sales, code):
    with pytest.raises(ValueError):
        Interpreter(read_csv(sales)).run(code)


def test_executor_timeout(sales):
    error = TimeoutExpired("worker", 15)
    with patch("subprocess.run", side_effect=error):
        output = code_executor(AgentState(sales, "Вопрос", code="result = 1"))
    assert "время" in output["error"]
    assert output["result"] == ""


def test_calculation_uses_rows_beyond_preview(tmp_path):
    path = tmp_path / "long.csv"
    path.write_text("cost\n" + "1\n" * 100 + "17\n", encoding="utf-8")
    state = AgentState(path, "Сумма", code='result = df["cost"].sum()')
    output = code_executor(state)
    assert output == {"result": "117", "error": ""}
