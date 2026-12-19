from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(min_length=1, max_length=500_000)

    def text(self) -> str:
        return f"Пользователь — {self.question}\nАссистент — {self.answer}"


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    file_id: UUID | None = None
    question: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list)

    def prompt(self) -> str:
        if not self.history:
            return self.question
        dialogue = "\n".join(turn.text() for turn in self.history)
        return f"Переписка —\n{dialogue}\nТекущий вопрос — {self.question}"
