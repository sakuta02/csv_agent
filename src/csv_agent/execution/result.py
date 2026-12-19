import pandas as pd


def format_result(value) -> str:
    if isinstance(value, pd.DataFrame):
        text = value.to_string(max_rows=50, max_cols=12, max_colwidth=100)
    elif isinstance(value, pd.Series):
        text = value.to_string(max_rows=50)
    else:
        text = str(value)
    if len(text) > 4000:
        return text[:4000] + "\nВывод сокращён."
    return text
