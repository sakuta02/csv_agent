from pathlib import Path

import pytest


@pytest.fixture
def sales() -> Path:
    return Path(__file__).parents[1] / "examples" / "sales.csv"


@pytest.fixture
def orders() -> Path:
    return Path(__file__).parents[1] / "src/csv_agent/web/static/orders.csv"
