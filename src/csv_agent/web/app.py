import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from csv_agent.graph import build_graph
from csv_agent.web import chat, files, markdown
from csv_agent.web.storage import clean_files

STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(application: FastAPI):
    with TemporaryDirectory(prefix="csv-agent-") as directory:
        application.state.directory = Path(directory)
        application.state.graph = build_graph()
        cleanup = asyncio.create_task(clean_files(Path(directory)))
        try:
            yield
        finally:
            cleanup.cancel()
            with suppress(asyncio.CancelledError):
                await cleanup


app = FastAPI(title="CSV Agent", lifespan=lifespan)
app.include_router(files.router)
app.include_router(markdown.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


def main():
    uvicorn.run(app, host="127.0.0.1", port=8000)
