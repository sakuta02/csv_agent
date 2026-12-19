import * as api from "./api.js"
import { byId, showFile, preview, resetChat, newQuestion, scrollDown } from "./view.js"
import { showProgress } from "./progress.js"
import { showAnswer, showDocument } from "./markdown.js"

api.modelName()
  .then(info => {
    byId("model").textContent = info.name
    if (info.provider === "openai") {
      document.querySelector("footer small").textContent =
        "Внешний API получает вопрос, образец CSV и результаты расчётов"
    }
  })
  .catch(() => { byId("model").textContent = "Модель недоступна" })

const input = byId("csv")
const question = byId("question")
const form = document.querySelector("form")
let file = null
let busy = false

function notice(text = "") {
  byId("notice").hidden = !text
  byId("notice").textContent = text
}

function refresh() {
  for (const id of ["upload", "example", "remove", "choose", "attach"]) byId(id).disabled = busy
  byId("clear").disabled = busy || !byId("messages").childElementCount
  byId("send").disabled = busy || !file || !question.value.trim()
  question.disabled = busy || !file
  question.placeholder = file ? "Спросите что-нибудь о данных…" : "Сначала загрузите CSV-файл"
  question.style.height = "auto"
  question.style.height = question.scrollHeight + "px"
}

async function changeFile(source) {
  if (busy) return
  busy = true
  notice()
  refresh()
  try {
    if (source && /\.(md|markdown)$/i.test(source.name)) {
      await showDocument(source)
      return
    }
    if (source === "example") {
      const response = await fetch("/static/orders.csv")
      if (!response.ok) throw new Error("Не удалось открыть пример.")
      source = new File([await response.blob()], "orders.csv")
    }
    const next = source ? await api.upload(source) : null
    if (file) await api.remove(file.file_id)
    if (file || !byId("messages").childElementCount) resetChat(next)
    file = next
    showFile(file)
    question.value = ""
  } catch (error) {
    notice(error.message)
  } finally {
    busy = false
    refresh()
  }
}

for (const picker of [input, byId("md")]) {
  picker.onchange = () => {
    if (picker.files.length) changeFile(picker.files[0])
    picker.value = ""
  }
}
byId("attach").onclick = () => byId("md").click()
byId("upload").onclick = byId("choose").onclick = () => input.click()
byId("example").onclick = () => changeFile("example")
byId("remove").onclick = () => changeFile(null)
byId("preview").onclick = () => preview(byId("grid").hidden)
byId("clear").onclick = () => {
  resetChat(file)
  refresh()
}
document.ondragover = event => {
  event.preventDefault()
  document.body.classList.add("drag")
}
document.ondragleave = () => document.body.classList.remove("drag")
document.ondrop = event => {
  event.preventDefault()
  document.body.classList.remove("drag")
  if (event.dataTransfer.files.length) changeFile(event.dataTransfer.files[0])
}
byId("suggestions").onclick = event => {
  if (event.target.tagName !== "BUTTON") return
  question.value = event.target.textContent
  refresh()
  form.requestSubmit()
}
question.oninput = refresh
question.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    form.requestSubmit()
  }
}
form.onsubmit = async event => {
  event.preventDefault()
  const text = question.value.trim()
  if (!text || busy || !file) return
  busy = true
  question.value = ""
  refresh()
  notice()
  const body = newQuestion(text)
  try {
    const answer = await api.ask(file.file_id, text, event => showProgress(body, event))
    await showAnswer(body, answer)
  } catch (error) {
    const message = body.querySelector("p")
    message.className = "error"
    message.textContent = error.message
  } finally {
    busy = false
    refresh()
    question.focus()
    scrollDown()
  }
}
refresh()
