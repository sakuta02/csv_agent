import csv
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, UploadFile

from csv_agent.dataset import read_csv
from csv_agent.web.storage import get_path

router = APIRouter(prefix="/api/files")
MAX_SIZE = 20 * 1024 * 1024


def preview(path: Path) -> dict:
    try:
        frame = read_csv(path)
    except UnicodeDecodeError as exc:
        raise HTTPException(422, "Сохраните CSV в кодировке UTF-8.") from exc
    except (ValueError, csv.Error) as exc:
        raise HTTPException(422, "Проверьте заголовок и строки CSV.") from exc
    if frame.empty:
        raise HTTPException(422, "В таблице нет строк с данными.")
    rows = frame.head(10).astype("string").fillna("")
    return {
        "rows": len(frame),
        "columns": frame.columns.tolist(),
        "types": frame.dtypes.astype(str).tolist(),
        "preview": [[cell[:200] for cell in row] for row in rows.values],
    }


@router.post("", status_code=201)
def upload(request: Request, file: UploadFile):
    name = Path(file.filename or "").name
    if not name.lower().endswith(".csv"):
        raise HTTPException(415, "Выберите файл с расширением .csv.")
    data = file.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(413, "Размер файла превышает 20 МБ.")
    if b"\x00" in data:
        raise HTTPException(422, "Нужен текстовый CSV в кодировке UTF-8.")

    file_id = uuid4()
    path = request.app.state.directory / f"{file_id}.csv"
    try:
        path.write_bytes(data)
        info = preview(path)
    except (HTTPException, OSError):
        path.unlink(missing_ok=True)
        raise
    return {"file_id": file_id, "name": name, **info}


@router.get("/{file_id}")
def get_preview(request: Request, file_id: UUID):
    return preview(get_path(request.app.state.directory, file_id))


@router.delete("/{file_id}", status_code=204)
def remove(request: Request, file_id: UUID):
    path = request.app.state.directory / f"{file_id}.csv"
    path.unlink(missing_ok=True)
