import json

import pytest


def test_query_eval_apply_and_named_aggregation(sales, calculate):
    code = """
import pandas as pd
import numpy as np
floor = 100
rows = df.query("цена > @floor").eval("выручка = количество * цена")
rows["итог"] = rows.apply(lambda row: np.round(row["выручка"]), axis=1)
stats = rows.groupby("город").agg(
    выручка=("итог", "sum"),
    заказы=("товар", "size"),
)
result = stats.to_json(orient="index")
"""
    assert json.loads(calculate(sales, code)) == {
        "Казань": {"выручка": 750, "заказы": 2},
        "Москва": {"выручка": 500, "заказы": 2},
    }


def test_pivot_join_and_transform(sales, calculate):
    code = """
totals = df.groupby("город")["количество"].transform("sum")
df["доля"] = df["количество"] / totals
wide = pd.pivot_table(df, index="город", columns="товар", values="доля")
cities = pd.DataFrame({"город": ["Москва", "Казань"], "id": [1, 2]})
rows = cities.merge(wide, on="город", validate="one_to_one")
result = rows.set_index("id")["Чай"].round(3).to_json()
"""
    assert json.loads(calculate(sales, code)) == {"1": 0.667, "2": 0.25}


def test_resample_and_rolling(tmp_path, calculate):
    path = tmp_path / "events.csv"
    path.write_text(
        "dt,x\n2026-01-01,2\n2026-01-01,4\n2026-01-03,6\n",
        encoding="utf-8",
    )
    code = """
df["dt"] = pd.to_datetime(df["dt"]).dt.tz_localize("Europe/Moscow")
daily = df.set_index("dt")["x"].resample("D").sum()
result = daily.rolling(2, min_periods=1).mean().to_list()
"""
    assert json.loads(calculate(path, code)) == [6, 3, 3]


def test_python_functions_loops_and_numpy(sales, calculate):
    code = """
def spread(series):
    return int(np.ptp(series))
stats = {}
for name in df.select_dtypes(include="number"):
    stats[name] = spread(df[name])
print(stats["количество"], stats["цена"])
"""
    assert calculate(sales, code) == "2 50"


def test_in_memory_csv_and_markdown(sales, calculate):
    code = """
from io import StringIO
data = df.to_csv(index=False)
reloaded = pd.read_csv(StringIO(data))
reloaded.head(1).to_markdown(index=False)
"""
    output = calculate(sales, code)
    assert "Москва" in output and "Чай" in output and "|" in output


def test_optional_statistics(sales, calculate):
    code = 'df["цена"].corr(df["цена"], method="spearman")'
    assert float(calculate(sales, code)) == pytest.approx(1.0)


def test_expression_does_not_replace_explicit_result(sales, calculate):
    assert calculate(sales, "result = df.shape[0]\nprint(7)") == "4"


def test_index_reassignment(sales, calculate):
    assert calculate(sales, "df.index = [1, 2, 3, 4]\ndf.index.max()") == "4"
