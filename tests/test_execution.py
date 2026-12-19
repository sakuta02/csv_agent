import json
from unittest.mock import patch

import pytest

from csv_agent.nodes.tool_executor import run_tool
from csv_agent.state import Call


def test_revenue_by_city(sales, calculate):
    code = """
df["сумма"] = df["количество"] * df["цена"]
result = df.groupby("город")["сумма"].sum().to_json()
"""
    assert json.loads(calculate(sales, code)) == {"Казань": 750, "Москва": 500}


def test_filter_and_average(sales, calculate):
    code = (
        'rows = df[(df["город"] == "Казань") & (df["цена"] > 100)]\n'
        'result = round(rows["цена"].mean(), 2)'
    )
    assert float(calculate(sales, code)) == 175


def test_dates_and_missing_values(tmp_path, calculate):
    path = tmp_path / "records.csv"
    data = "date;value\n2026-01-02;5\n2026-01-03;\n"
    path.write_text(data, encoding="utf-8")
    code = (
        'month = pd.to_datetime(df["date"]).dt.month\n'
        'result = df["value"].fillna(0).groupby(month).mean().to_json()'
    )
    assert json.loads(calculate(path, code)) == {"1": 2.5}


def test_missing_result(sales):
    call = Call(name="execute_python", arguments={"code": "value = 42"})
    assert "result" in run_tool(sales, call)["error"]


def test_executor_timeout(sales):
    with patch("csv_agent.nodes.tool_executor.TIMEOUT", 1):
        args = {"code": "while True: pass"}
        call = Call(name="execute_python", arguments=args)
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
    "df.index = [1, 2]",
    'df.columns = ["a", "b"]',
])
def test_invalid_assignments(sales, code):
    args = {"code": code + "\nresult = df"}
    output = run_tool(sales, Call(name="execute_python", arguments=args))
    assert "ValueError" in output["error"]
