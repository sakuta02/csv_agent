from ollama import Tool


def tool(name: str, description: str, argument: str = "") -> Tool:
    properties = {argument: {"type": "string"}} if argument else {}
    return Tool.model_validate({
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    })


TOOLS = [
    tool("get_schema", "Количество строк, столбцов, названия и типы данных."),
    tool("preview_data", "Посмотреть первые 10 строк исходной таблицы."),
    tool("get_statistics", "Описательная статистика столбцов всей таблицы."),
    tool("check_missing_values", "Число пропусков в каждом столбце."),
    tool("get_unique_values", "Значения столбца и их частоты.", "column"),
    tool(
        "execute_python",
        "Python с pandas (pd) и NumPy (np) по всей исходной df. Код строкой "
        "в code. Присвой ответ переменной result.",
        "code",
    ),
]
