import { renderMarkdown } from "./api.js"

async function render(text) {
  const result = await renderMarkdown(text)
  const article = document.createElement("div")
  article.className = "markdown"
  article.innerHTML = result.html
  return article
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
