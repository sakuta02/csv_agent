import json
import sys
from pathlib import Path

import pandas as pd

from csv_agent.dataset import read_csv
from csv_agent.tools.table import HANDLERS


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


def main():
    frame = read_csv(Path(sys.argv[1]))
    call = json.load(sys.stdin)
    handler = HANDLERS[call["name"]]
    value = handler(frame, **call["arguments"])
    print(format_result(value))


if __name__ == "__main__":
    main()
