import ast
from typing import Any

import pandas as pd

from csv_agent.execution.operations import (
    BINARY,
    FUNCTIONS,
    METHODS,
    PANDAS_FUNCTIONS,
    PROPERTIES,
    UNARY,
)


class Interpreter(ast.NodeVisitor):
    """Вычисляет только явно разрешённые конструкции Python над таблицей."""

    def __init__(self, frame: pd.DataFrame):
        self.names: dict[str, Any] = {"df": frame}

    def run(self, code: str):
        statements = ast.parse(code).body
        for statement in statements:
            if statement is statements[-1] and isinstance(statement, ast.Expr):
                self.names["result"] = self.visit(statement.value)
            else:
                self.visit(statement)
        if self.names.get("result") is None:
            raise ValueError("Сохраните вычисленное значение в result.")
        return self.names["result"]

    def generic_visit(self, node):
        raise ValueError(f"Недоступная конструкция — {type(node).__name__}")

    def visit_Assign(self, node):
        if len(node.targets) != 1:
            raise ValueError("Используйте одиночное присваивание.")
        target = node.targets[0]
        value = self.visit(node.value)
        if isinstance(target, ast.Name):
            self.names[target.id] = value
        elif isinstance(target, ast.Subscript):
            table = self.visit(target.value)
            table[self.visit(target.slice)] = value
        elif isinstance(target, ast.Attribute) and target.attr == "columns":
            table = self.visit(target.value)
            if not isinstance(table, pd.DataFrame):
                raise ValueError("Для изменения columns нужен DataFrame.")
            table.columns = value
        else:
            raise ValueError(
                "Используйте переменную, столбец или DataFrame.columns."
            )

    def visit_Name(self, node):
        if node.id not in self.names:
            raise NameError(f"Неизвестная переменная — {node.id}")
        return self.names[node.id]

    def visit_Constant(self, node):
        return node.value

    def visit_List(self, node):
        return [self.visit(item) for item in node.elts]

    def visit_Tuple(self, node):
        return tuple(self.visit(item) for item in node.elts)

    def visit_Dict(self, node):
        values = {}
        for key, value in zip(node.keys, node.values):
            if key is None:
                raise ValueError("Распаковка словарей недоступна.")
            values[self.visit(key)] = self.visit(value)
        return values

    def visit_Subscript(self, node):
        return self.visit(node.value)[self.visit(node.slice)]

    def visit_Slice(self, node):
        parts = (node.lower, node.upper, node.step)
        return slice(*(self.visit(part) if part else None for part in parts))

    def visit_Attribute(self, node):
        if node.attr not in PROPERTIES:
            raise ValueError(f"Недоступное свойство — {node.attr}")
        return getattr(self.visit(node.value), node.attr)

    def visit_Call(self, node):
        function = self.resolve_function(node.func)
        args = [self.visit(item) for item in node.args]
        kwargs = {}
        for item in node.keywords:
            if item.arg is None:
                raise ValueError("Распаковка аргументов недоступна.")
            kwargs[item.arg] = self.visit(item.value)
        return function(*args, **kwargs)

    def resolve_function(self, node):
        """Разрешает прямой вызов функции или метода из списка операций."""
        if isinstance(node, ast.Name) and node.id in FUNCTIONS:
            return FUNCTIONS[node.id]
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "pd":
                if node.attr in PANDAS_FUNCTIONS:
                    return getattr(pd, node.attr)
            elif node.attr in METHODS:
                return getattr(self.visit(node.value), node.attr)
        raise ValueError(f"Недоступный вызов — {ast.unparse(node)}")

    def visit_BinOp(self, node):
        return self.binary(node.op, node.left, node.right)

    def visit_Compare(self, node):
        if len(node.ops) != 1:
            raise ValueError("Объедините отдельные сравнения через & или |.")
        return self.binary(node.ops[0], node.left, node.comparators[0])

    def binary(self, operation, left, right):
        function = BINARY.get(type(operation))
        if not function:
            raise ValueError("Недоступная бинарная операция.")
        return function(self.visit(left), self.visit(right))

    def visit_UnaryOp(self, node):
        function = UNARY.get(type(node.op))
        if not function:
            raise ValueError("Недоступная унарная операция.")
        return function(self.visit(node.operand))
