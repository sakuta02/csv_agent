from unittest.mock import patch

import pytest

from csv_agent.cli import main
from csv_agent.model import ask


def test_missing_file(tmp_path, capsys):
    path = tmp_path / "missing.csv"
    with patch("sys.argv", ["csv-agent", str(path), "Сколько строк?"]):
        with pytest.raises(SystemExit) as error:
            main()
    assert error.value.code == 1
    assert path.name in capsys.readouterr().err


def test_ollama_unavailable():
    with patch("csv_agent.model.PROVIDER", "ollama"), patch(
        "csv_agent.model.Client"
    ) as client:
        client.return_value.chat.side_effect = ConnectionError
        with pytest.raises(RuntimeError, match="ollama serve"):
            ask("Инструкция", "Вопрос")
        client.return_value.close.assert_called_once()


def test_empty_response():
    with patch("csv_agent.model.PROVIDER", "ollama"), patch(
        "csv_agent.model.Client"
    ) as client:
        client.return_value.chat.return_value.message.content = " "
        with pytest.raises(RuntimeError, match="пустой ответ"):
            ask("Инструкция", "Вопрос")
