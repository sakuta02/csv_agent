import pandas as pd


def get_schema(frame: pd.DataFrame):
    rows, columns = frame.shape
    return f"Строк — {rows}, столбцов — {columns}\n{frame.dtypes.to_string()}"


def preview_data(frame: pd.DataFrame):
    return frame.head(10)


def get_statistics(frame: pd.DataFrame):
    return frame.describe(include="all")


def check_missing_values(frame: pd.DataFrame):
    return frame.isna().sum()


def get_unique_values(frame: pd.DataFrame, column: str):
    return frame[column].value_counts(dropna=False)


HANDLERS = {
    "get_schema": get_schema,
    "preview_data": preview_data,
    "get_statistics": get_statistics,
    "check_missing_values": check_missing_values,
    "get_unique_values": get_unique_values,
}

TOOL_NAMES = {*HANDLERS, "execute_python"}
