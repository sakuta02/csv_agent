async function fetchChecked(url, options) {
  const response = await fetch(url, options)
  if (response.ok) return response
  const body = await response.json()
  const message = typeof body.detail === "string" ? body.detail : "Проверьте данные запроса."
  throw Object.assign(new Error(message), { status: response.status })
}

async function request(url, options) {
  const response = await fetchChecked(url, options)
  if (response.status !== 204) return response.json()
}

export function upload(file) {
  const data = new FormData()
  data.append("file", file)
  return request("/api/files", { method: "POST", body: data })
}

export function remove(id) {
  return request("/api/files/" + id, { method: "DELETE" })
}

export function filePreview(id) {
  return request("/api/files/" + id)
}

export function modelName() {
  return request("/api/model")
}

export async function ask(chat, question, onEvent) {
  const response = await fetchChecked("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      file_id: chat.file?.file_id,
      question,
      history: chat.turns.map(({ question, answer }) => ({ question, answer }))
    })
  })
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ""
  while (true) {
    const { done, value } = await reader.read()
    if (done) throw new Error("Сервер прервал анализ. Повторите вопрос.")
    buffer += value
    const frames = buffer.split("\n\n")
    buffer = frames.pop()
    for (const frame of frames) {
      if (!frame.startsWith("data: ")) continue
      const event = JSON.parse(frame.slice(6))
      if (event.type === "error") throw new Error(event.text)
      if (event.type === "answer") return event.answer
      onEvent(event)
    }
  }
}

export function renderMarkdown(text) {
  return request("/api/markdown", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text })
  })
}
