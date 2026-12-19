import os
from pathlib import Path

from dotenv import dotenv_values

ENV = dotenv_values(Path.cwd() / ".env", interpolate=False)
PROVIDER = os.getenv("MODEL_PROVIDER") or ENV.get("MODEL_PROVIDER") or "openai"
BASE_URL = (ENV.get("BASE_URL") or "").rstrip("/")
API_KEY = ENV.get("API_KEY") or ""
MODEL_NAME = (
    os.getenv("CSV_AGENT_MODEL")
    or ENV.get("MODEL_NAME")
    or "gpt-6.2-sol"
)
