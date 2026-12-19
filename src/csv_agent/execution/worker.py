import json
import sys
from pathlib import Path

from csv_agent.dataset import read_csv
from csv_agent.execution.result import format_result
from csv_agent.tools.table import HANDLERS


def main():
    frame = read_csv(Path(sys.argv[1]))
    call = json.load(sys.stdin)
    handler = HANDLERS[call["name"]]
    value = handler(frame, **call["arguments"])
    print(format_result(value))


if __name__ == "__main__":
    main()
