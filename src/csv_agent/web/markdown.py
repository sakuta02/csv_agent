from fastapi import APIRouter
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field

router = APIRouter()
parser = MarkdownIt("commonmark", {"html": False, "breaks": True})
parser.enable(["table", "strikethrough"])
parser.disable("image")


class Markdown(BaseModel):
    text: str = Field(max_length=500_000)


def render(text: str) -> str:
    """Оставляет только HTTP и HTTPS ссылки без встраивания медиа."""
    tokens = parser.parse(text)
    for token in tokens:
        for child in token.children or []:
            if child.type == "link_open":
                href = str(child.attrGet("href"))
                if not href.lower().startswith(("https://", "http://")):
                    child.attrs.pop("href", None)
                else:
                    child.attrSet("target", "_blank")
                    child.attrSet("rel", "noopener noreferrer")
    return parser.renderer.render(tokens, parser.options, {})


@router.post("/api/markdown")
def markdown(document: Markdown):
    return {"html": render(document.text)}
