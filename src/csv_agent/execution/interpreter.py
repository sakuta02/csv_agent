import ast
from contextlib import redirect_stdout
from io import StringIO
from types import FunctionType

import numpy as np
import pandas as pd

from csv_agent.execution.isolation import isolate


def compile_calculation(code: str):
    """Сохраняет последнее выражение, как при выполнении ячейки ноутбука."""
    tree = ast.parse(code, filename="<pandas>")
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last = tree.body[-1]
        assignment = ast.Assign(
            targets=[ast.Name(id="_last_value", ctx=ast.Store())],
            value=last.value,
        )
        tree.body[-1] = ast.copy_location(assignment, last)
        ast.fix_missing_locations(tree)
    return compile(tree, "<pandas>", "exec")


def calculate(frame: pd.DataFrame, code: str):
    """Запускается только в изолированном процессе после включения защиты."""
    isolate()
    namespace = {"df": frame, "pd": pd, "np": np, "__name__": "__main__"}
    output = StringIO()
    with redirect_stdout(output):
        calculation = FunctionType(compile_calculation(code), namespace)
        calculation()
    for name in ("result", "_last_value"):
        if namespace.get(name) is not None:
            return namespace[name]
    if output.getvalue().strip():
        return output.getvalue().strip()
    raise ValueError("Сохраните вычисленное значение в result.")
