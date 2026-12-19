from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict


class AgentInput(TypedDict):
    path: Path
    question: str


class Call(TypedDict):
    name: str
    arguments: dict


class Step(Call):
    result: str
    error: str


@dataclass
class AgentState:
    path: Path
    question: str
    preview: str = ""
    plan: str = ""
    call: Call | None = None
    steps: list[Step] = field(default_factory=list)
    code: str = ""
    result: str = ""
    error: str = ""
    answer: str = ""
