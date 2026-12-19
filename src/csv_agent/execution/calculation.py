import json
import os
import sys
from io import StringIO

from csv_agent.dataset import parse_csv
from csv_agent.execution.interpreter import calculate
from csv_agent.execution.result import format_result


def main():
    code = json.loads(sys.stdin.buffer.readline())
    with StringIO(sys.stdin.buffer.read().decode("utf-8-sig")) as source:
        frame = parse_csv(source)
    sys.stdin.close()
    os.environ.clear()
    value = calculate(frame, code)
    print(format_result(value))


if __name__ == "__main__":
    main()
