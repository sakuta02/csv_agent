import pandas as pd

from csv_agent.execution.interpreter import Interpreter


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


def execute_python(frame: pd.DataFrame, code: str):
    return Interpreter(frame).run(code)


HANDLERS = {
    "get_schema": get_schema,
    "preview_data": preview_data,
    "get_statistics": get_statistics,
    "check_missing_values": check_missing_values,
    "get_unique_values": get_unique_values,
    "execute_python": execute_python,
}
