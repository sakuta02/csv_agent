from hashlib import sha256
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

STATIC = Path(__file__).parent / "static"
assets = StaticFiles(directory=STATIC)
router = APIRouter()


def asset_version() -> str:
    """Обновляет общий адрес стилей и всех импортируемых модулей."""
    digest = sha256()
    for path in sorted(STATIC.iterdir()):
        if path.is_file() and path.suffix in {".js", ".css", ".svg", ".html"}:
            digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


@router.get("/", include_in_schema=False)
def index():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    page = html.replace("/static/", f"/ui/{asset_version()}/")
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})
