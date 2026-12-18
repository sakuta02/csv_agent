import csv
from pathlib import Path

import pandas as pd


def read_csv(path: Path, rows: int | None = None) -> pd.DataFrame:
    with path.open(encoding="utf-8-sig", newline="") as source:
        sample = source.read(8192)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","
        source.seek(0)
        return pd.read_csv(source, sep=delimiter, nrows=rows)


def describe_csv(path: Path) -> str:
    """Даёт модели названия, примерные типы и несколько строк таблицы."""
    frame = read_csv(path, rows=100)
    if frame.empty:
        raise ValueError("CSV не содержит строк с данными.")
    types = frame.dtypes.astype(str).to_dict()
    sample = frame.head(5).to_json(orient="records", force_ascii=False) or "[]"
    return f"Столбцы и типы в образце — {types}\nПример — {sample[:2000]}"
