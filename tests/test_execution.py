from subprocess import TimeoutExpired
from unittest.mock import patch

import pytest

from csv_agent.dataset import read_csv
from csv_agent.execution.interpreter import Interpreter
from csv_agent.nodes.tool_executor import run_tool
from csv_agent.state import Call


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
        call = Call(name="execute_python", arguments={"code": "result = 1"})
        output = run_tool(sales, call)
    assert "время" in output["error"]
    assert output["result"] == ""


def test_calculation_uses_rows_beyond_preview(tmp_path):
    path = tmp_path / "long.csv"
    path.write_text("cost\n" + "1\n" * 100 + "17\n", encoding="utf-8")
    args = {"code": 'result = df["cost"].sum()'}
    output = run_tool(path, Call(name="execute_python", arguments=args))
    assert output == {"result": "117", "error": ""}


def test_rename_columns_after_grouping(tmp_path):
    path = tmp_path / "passengers.csv"
    path.write_text(
        "Survived,Sex,Age\n0,female,20\n0,female,30\n0,female,\n"
        "0,male,42\n1,male,10\n1,female,70\n",
        encoding="utf-8",
    )
    code = """
df_filtered = df[df['Survived'] == 0]
result = df_filtered.groupby('Sex')['Age'].mean().reset_index()
result.columns = ['Sex', 'Average_Age']
result
"""
    call = Call(name="execute_python", arguments={"code": code})
    output = run_tool(path, call)
    assert output["error"] == ""
    assert output["result"].split() == [
        "Sex", "Average_Age", "0", "female", "25.0", "1", "male", "42.0",
    ]


@pytest.mark.parametrize("code", [
    "df.__class__ = 1",
    "df.index = [1, 2, 3, 4]",
    'df["цена"].columns = ["цена"]',
    'df.columns = ["a", "b"]',
])
def test_invalid_assignments(sales, code):
    with pytest.raises(ValueError):
        Interpreter(read_csv(sales)).run(code + "\nresult = df")
