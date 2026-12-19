from unittest.mock import Mock

import pytest

from csv_agent.graph import build_graph
from csv_agent.nodes.tool_executor import run_tool
from csv_agent.state import Call


@pytest.fixture(name="passengers")
def passenger_table(tmp_path):
    path = tmp_path / "passengers.csv"
    path.write_text(
        "PassengerId,Survived,Sex,Age,Pclass,SibSp,Parch,Fare,Embarked\n"
        "1,0,male,20,3,1,0,10,S\n"
        "2,1,female,30,1,0,1,25,C\n"
        "3,0,female,,3,2,1,16,S\n"
        ",1,male,40,1,0,0,23,\n"
        "5,0,male,50,2,0,0,19,Q\n",
        encoding="utf-8",
    )
    return path


def test_group_size_and_table_size(passengers, calculate):
    code = 'result = df.groupby("Survived").size()'
    call = Call(name="execute_python", arguments={"code": code})
    output = run_tool(passengers, call)
    assert not output["error"]
    assert output["result"].split() == ["Survived", "0", "3", "1", "2"]
    assert calculate(passengers, "df.size") == "45"


def test_overview_with_transposed_statistics(passengers, calculate):
    code = """
result = {
    "rows": len(df),
    "columns": df.shape[1],
    "dtypes": df.dtypes.astype(str),
    "missing_percent": (df.isna().mean() * 100).round(2),
    "statistics": df.describe().T,
    "counts": {"Sex": df["Sex"].value_counts(dropna=False)},
    "survival_by_class": df.groupby("Pclass")["Survived"].mean(),
}
assert (result["rows"], result["columns"]) == (5, 9)
pd.testing.assert_series_equal(result["dtypes"], df.dtypes.astype(str))
assert result["statistics"].loc["Age", "mean"] == 35
assert result["missing_percent"]["Age"] == 20
assert result["counts"]["Sex"].to_dict() == {"male": 3, "female": 2}
assert result["survival_by_class"].to_dict() == {1: 1, 2: 0, 3: 0}
result = result["rows"]
"""
    assert calculate(passengers, code) == "5"


def test_filtered_copy_is_independent(passengers, calculate):
    code = """
rows = df[df["PassengerId"].notna()].copy()
rows["FamilySize"] = rows["SibSp"] + rows["Parch"] + 1
rows["SurvivalRate"] = rows["Survived"]
result = {
    "rows": rows.shape[0],
    "stats": rows[["Age", "FamilySize"]].describe().T,
    "survival": rows.groupby("Sex")["SurvivalRate"].mean(),
    "ports": rows.groupby("Embarked")["PassengerId"].count(),
}
assert result["rows"] == 4
assert result["stats"].loc["FamilySize", "max"] == 4
assert result["survival"].to_dict() == {"female": 0.5, "male": 0}
assert result["ports"].to_dict() == {"S": 2, "C": 1, "Q": 1}
assert "FamilySize" not in df.columns
result = result["rows"]
"""
    assert calculate(passengers, code) == "4"


@pytest.mark.parametrize("dtype", ["str", "int", "float", "bool"])
def test_dtype_keyword(passengers, dtype, calculate):
    code = f"""
values = df["Survived"].astype(dtype={dtype})
pd.testing.assert_series_equal(values, df["Survived"].astype("{dtype}"))
result = len(values)
"""
    assert calculate(passengers, code) == "5"


def test_repair_focuses_on_failed_step(passengers):
    broken = "selected = df.copy()\n" * 100 + "result = selected.unknown()"
    corrected = 'result = df.groupby("Survived").size()'
    model = Mock(side_effect=["План", corrected, "Трое из пяти."])
    choose = Mock(side_effect=[
        Call(name="get_schema", arguments={}),
        Call(name="execute_python", arguments={"code": broken}),
        None,
    ])
    graph = build_graph(model, choose)
    state = graph.invoke({
        "path": passengers, "question": "Структура и группы выживания",
    })
    prompt = model.call_args_list[1].args[1]
    assert broken in prompt
    assert "AttributeError" in prompt
    assert "get_schema" not in prompt
    assert state["steps"][1]["error"]
    assert not state["error"]
    assert state["result"].split() == ["Survived", "0", "3", "1", "2"]
