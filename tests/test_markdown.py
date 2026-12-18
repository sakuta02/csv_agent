from fastapi.testclient import TestClient

from csv_agent.web.app import app
from csv_agent.web.markdown import render


def test_markdown_document():
    text = (
        "# Итоги\n\n- **Москва**\n- Казань\n\n"
        "| Имя | Сумма |\n| --- | ---: |\n| Чай | 120 |\n\n"
        "```python\nresult = df.head()\n```"
    )
    with TestClient(app) as client:
        reply = client.post("/api/markdown", json={"text": text})
        assert not list(app.state.directory.iterdir())
    assert reply.status_code == 200
    html = reply.json()["html"]
    assert "<h1>Итоги</h1>" in html
    assert "<li><strong>Москва</strong>" in html
    assert "<table>" in html
    assert "<td>Чай</td>" in html
    assert '<pre><code class="language-python">' in html


def test_plain_html_and_unsafe_links():
    html = render(
        "<script>alert(1)</script>\n\n"
        "[a](javascript:alert(1)) [b](file:///etc/hosts) "
        "![media](https://example.org/pixel) [doc](/api/files)"
    )
    assert "&lt;script&gt;" in html
    assert "<script" not in html
    assert "<img" not in html
    assert 'href="javascript:' not in html
    assert 'href="file:' not in html
    assert 'href="/api' not in html


def test_external_links():
    html = render("[Пример](https://example.org)")
    assert 'href="https://example.org"' in html
    assert 'rel="noopener noreferrer"' in html


def test_markdown_size_limit():
    with TestClient(app) as client:
        body = {"text": "a" * 500_001}
        assert client.post("/api/markdown", json=body).status_code == 422
