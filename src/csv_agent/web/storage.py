import asyncio
import os
import time
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException

LIFETIME = 3600


def get_path(directory: Path, file_id: UUID) -> Path:
    path = directory / f"{file_id}.csv"
    try:
        if time.time() - path.stat().st_mtime > LIFETIME:
            path.unlink()
            raise FileNotFoundError
        os.utime(path)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Загрузите файл заново.") from exc
    return path


async def clean_files(directory: Path):
    """Удаляет неактивные загрузки, даже если пользователь закрыл вкладку."""
    while True:
        await asyncio.sleep(60)
        for path in directory.glob("*.csv"):
            try:
                if time.time() - path.stat().st_mtime > LIFETIME:
                    path.unlink()
            except FileNotFoundError:
                continue
