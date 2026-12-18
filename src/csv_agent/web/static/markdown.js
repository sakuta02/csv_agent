import { renderMarkdown } from "./api.js"
import { byId, element } from "./view.js"

async function render(text) {
  const result = await renderMarkdown(text)
  const article = document.createElement("div")
  article.className = "markdown"
  article.innerHTML = result.html
  return article
}

export async function showDocument(file) {
  if (!/\.(md|markdown)$/i.test(file.name)) throw new Error("Выберите файл .md")
  if (file.size > 500000) throw new Error("Размер Markdown превышает 500 КБ.")
  const text = await file.text()
  if (!text.trim()) throw new Error("Файл пуст.")
  const details = document.createElement("details")
  details.className = "document"
  details.open = true
  details.append(element("summary", file.name), await render(text))
  byId("suggestions").hidden = true
  byId("messages").append(details)
  byId("feed").scrollTop = details.offsetTop - byId("feed").offsetTop
}

export async function showAnswer(body, text) {
  const status = body.querySelector(".pending")
  try {
    status.replaceWith(await render(text))
  } catch {
    status.className = "plain"
    status.textContent = text
  }
}
