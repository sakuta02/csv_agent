from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict


class AgentInput(TypedDict):
    path: Path
    question: str


@dataclass
class AgentState:
    path: Path
    question: str
    preview: str = ""
    plan: str = ""
    code: str = ""
    attempts: int = 0
    result: str = ""
    error: str = ""
    answer: str = ""
