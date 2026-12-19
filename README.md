# CSV Agent

Чат для анализа CSV на FastAPI, LangGraph и pandas.

## Запуск

Нужны Python 3.11–3.14 и Poetry 2. Для расчётов на Linux установите bubblewrap, на Windows используйте WSL 2 с bubblewrap.

Создайте .env по образцу [.env.example](.env.example) и укажите ключ ModuleAPI в API_KEY.

    poetry install
    poetry run csv-web

Откройте [чат](http://127.0.0.1:8000), загрузите CSV в UTF-8 до 20 МБ и задайте вопрос.

Расчёты выполняются локально. ModuleAPI получает переписку, образец CSV и результаты расчётов.

## Терминал

    poetry run csv-agent examples/sales.csv "Какая средняя цена по каждому товару?"

## Проверки

    poetry run pytest -m "not live_api"
    poetry run pylint src tests
    poetry run flake8 src tests
