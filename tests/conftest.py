from pathlib import Path

import pytest


@pytest.fixture
def sales() -> Path:
    return Path(__file__).parents[1] / "examples" / "sales.csv"


@pytest.fixture
def orders() -> Path:
    return Path(__file__).parents[1] / "src/csv_agent/web/static/orders.csv"


@pytest.fixture(autouse=True)
def local_integration_tests(request, monkeypatch):
    if request.node.get_closest_marker("ollama"):
        monkeypatch.setattr("csv_agent.model.PROVIDER", "ollama")
        monkeypatch.setattr("csv_agent.model.MODEL_NAME", "qwen3:8b")
