from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from csv_agent.settings import MODEL_NAME, PROVIDER
from csv_agent.state import AgentInput
from csv_agent.web.events import stream_events
from csv_agent.web.storage import get_path

router = APIRouter()


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    file_id: UUID
    question: str = Field(min_length=1, max_length=2000)


def inputs(request: Request, message: Question) -> AgentInput:
    path = get_path(request.app.state.directory, message.file_id)
    return AgentInput(path=path, question=message.question)


@router.get("/api/model")
def model_name():
    return {"name": MODEL_NAME, "provider": PROVIDER}


@router.post("/api/chat")
def chat(request: Request, message: Question):
    """Каждый запрос начинает новый анализ с чистой историей."""
    try:
        result = request.app.state.graph.invoke(inputs(request, message))
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    if result["error"]:
        raise HTTPException(422, result["answer"])
    return {
        "answer": result["answer"],
        "code": result["code"],
        "result": result["result"],
        "steps": result["steps"],
    }


@router.post("/api/chat/stream")
def stream(request: Request, message: Question):
    events = stream_events(request.app.state.graph, inputs(request, message))
    return StreamingResponse(
        events, media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
