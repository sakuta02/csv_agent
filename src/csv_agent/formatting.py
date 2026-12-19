import csv
from io import StringIO
from itertools import islice

import pandas as pd


def detect_separator(sample: str) -> str:
    """Сверяет ширину записей с заголовком с учётом кавычек и переносов."""
    best = (0, 0)
    separator = ","
    for char in ",;\t|":
        reader = csv.reader(StringIO(sample), delimiter=char)
        rows = [row for row in islice(reader, 30) if row]
        if not rows or len(rows[0]) < 2:
            continue
        width = len(rows[0])
        score = (sum(len(row) == width for row in rows), width)
        if score > best:
            best = score
            separator = char
    return separator


def parse_numbers(frame: pd.DataFrame) -> None:
    """Распознаёт числа с десятичной запятой и пробелами между тысячами."""
    for name in frame.select_dtypes(include=["str", "object"]):
        values = frame[name].str.strip()
        if not values.str.contains(r"\d[,\s]\d", na=False).any():
            continue
        pattern = r"[+-]?(?:\d+|\d{1,3}(?:\s\d{3})+)(?:[,.]\d+)?"
        if values.str.fullmatch(pattern, na=True).all():
            values = values.str.replace(r"\s", "", regex=True)
            frame[name] = pd.to_numeric(values.str.replace(",", "."))
