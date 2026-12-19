from pathlib import Path
from typing import TextIO

import pandas as pd

from csv_agent.formatting import detect_separator, parse_numbers


def read_csv(path: Path, rows: int | None = None) -> pd.DataFrame:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return parse_csv(source, rows)


def parse_csv(source: TextIO, rows: int | None = None) -> pd.DataFrame:
    delimiter = detect_separator(source.read(32768))
    source.seek(0)
    frame = pd.read_csv(source, sep=delimiter, nrows=rows)
    if not isinstance(frame.index, pd.RangeIndex):
        raise ValueError("Число полей не совпадает с заголовком.")
    parse_numbers(frame)
    return frame


def describe_csv(path: Path) -> str:
    """Даёт модели названия, примерные типы и несколько строк таблицы."""
    frame = read_csv(path, rows=100)
    if frame.empty:
        raise ValueError("CSV не содержит строк с данными.")
    types = frame.dtypes.astype(str).to_dict()
    sample = frame.head(5).to_json(orient="records", force_ascii=False) or "[]"
    return f"Столбцы и типы в образце — {types}\nПример — {sample[:2000]}"
