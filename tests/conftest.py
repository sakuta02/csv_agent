from pathlib import Path

import pytest


@pytest.fixture
def sales() -> Path:
    return Path(__file__).parents[1] / "examples" / "sales.csv"
