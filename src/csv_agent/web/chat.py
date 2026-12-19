from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from csv_agent.settings import MODEL_NAME, PROVIDER
from csv_agent.state import AgentInput
from csv_agent.web.dialogue import Question
from csv_agent.web.events import event, stream_events
from csv_agent.web.intent import converse, needs_table
from csv_agent.web.storage import get_path

router = APIRouter()


def route(request: Request, message: Question) -> AgentInput | str:
    """Возвращает готовую реплику или входные данные для анализа CSV."""
    prompt = message.prompt()
    try:
        if not needs_table(prompt):
            return converse(prompt, has_file=message.file_id is not None)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    if not message.file_id:
        return "Загрузите CSV, чтобы я мог проверить данные таблицы."
    path = get_path(request.app.state.directory, message.file_id)
    return AgentInput(path=path, question=prompt)


@router.get("/api/model")
def model_name():
    return {"name": MODEL_NAME, "provider": PROVIDER}


@router.post("/api/chat")
def chat(request: Request, message: Question):
    inputs = route(request, message)
    if isinstance(inputs, str):
        return {"answer": inputs, "code": "", "result": "", "steps": []}
    try:
        result = request.app.state.graph.invoke(inputs)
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
    inputs = route(request, message)
    if isinstance(inputs, str):
        events = iter([event("answer", answer=inputs)])
    else:
        events = stream_events(request.app.state.graph, inputs)
    return StreamingResponse(
        events, media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
