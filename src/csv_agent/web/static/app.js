import * as api from "./api.js"
import { byId, showFile, preview, resetChat, newQuestion, scrollDown } from "./view.js"
import { chats, current, emptyChat, save, select, showChats, title } from "./chats.js"
import { bindFiles, uploadFile } from "./files.js"
import { showProgress } from "./progress.js"
import { showAnswer } from "./markdown.js"

const question = byId("question")
const form = document.querySelector("form")
let file = null
let busy = false

api.modelName().then(info => {
  if (info.provider === "openai") {
    document.querySelector("footer small").textContent =
      "Проект Мазоватова Савелия и Снежаны Ниценко"
  }
}).catch(() => {})

function notice(text = "") {
  byId("notice").hidden = !text
  byId("notice").textContent = text
}

function refresh() {
  const hasMessages = !!byId("messages").childElementCount
  byId("intro").hidden = !!file || hasMessages
  byId("add").hidden = !!file || !hasMessages
  byId("clear").disabled = busy || !hasMessages
  byId("send").disabled = busy || !question.value.trim()
  question.disabled = busy
  question.placeholder = file ? "Спросите что-нибудь о данных…" : "Напишите сообщение…"
  question.style.height = "auto"
  question.style.height = question.scrollHeight + "px"
}

function setBusy(value) {
  busy = value
  showChats(openChat, deleteChat)
  for (const id of ["upload", "example", "remove", "choose", "add", "new"]) byId(id).disabled = busy
  for (const button of document.querySelectorAll("#chats button")) button.disabled = busy
  refresh()
}

function menu(open) {
  document.body.classList.toggle("menu-open", open)
  byId("menu").setAttribute("aria-expanded", String(open))
}

function forgetFile() {
  file = null
  current.file = null
  save()
  showFile(null)
  byId("suggestions").hidden = true
}

async function openChat(chat) {
  menu(false)
  if (busy) return
  select(chat)
  notice()
  question.value = ""
  file = null
  showFile(null)
  resetChat(null)
  setBusy(true)
  try {
    if (chat.file) {
      const info = await api.filePreview(chat.file.file_id)
      file = { ...chat.file, ...info }
      showFile(file)
      preview(!chat.turns.length)
      resetChat(file)
    }
  } catch (error) {
    if (error.status === 404) forgetFile()
    notice(error.message)
  }
  await Promise.all(chat.turns.map(turn => showAnswer(newQuestion(turn.question), turn.answer)))
  setBusy(false)
  scrollDown()
}

async function deleteChat(chat) {
  if (busy || !window.confirm("Удалить чат «" + title(chat) + "»?")) return
  setBusy(true)
  try {
    if (chat.file) await api.remove(chat.file.file_id)
    chats.splice(chats.indexOf(chat), 1)
    if (chat !== current) save()
  } catch (error) {
    notice(error.message)
  } finally {
    setBusy(false)
  }
  if (!chats.includes(current)) await openChat(chats[0] || emptyChat())
}

async function changeFile(source) {
  if (busy) return
  if (source && source !== "example" && !/\.csv$/i.test(source.name)) {
    notice("Выберите файл с расширением .csv.")
    return
  }
  if (current.file && current.turns.length) {
    if (!window.confirm("Смена таблицы очистит переписку. Продолжить?")) return
  }
  setBusy(true)
  notice()
  try {
    const next = source ? await uploadFile(source) : null
    if (current.file) {
      await api.remove(current.file.file_id)
      current.turns = []
    }
    file = next
    current.file = file ? { file_id: file.file_id, name: file.name } : null
    save(true)
    showFile(file)
    if (!current.turns.length) resetChat(file)
  } catch (error) {
    notice(error.message)
  } finally {
    setBusy(false)
  }
}

byId("menu").onclick = () => menu(!document.body.classList.contains("menu-open"))
byId("new").onclick = () => {
  const blank = chats.find(chat => !chat.file && !chat.turns.length)
  openChat(blank || emptyChat())
}
bindFiles(changeFile)
byId("preview").onclick = () => preview(byId("grid").hidden)
byId("clear").onclick = () => {
  if (!window.confirm("Очистить переписку в этом чате?")) return
  current.turns = []
  save()
  resetChat(file)
  setBusy(false)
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
  if (!text || busy) return
  question.value = ""
  const body = newQuestion(text)
  setBusy(true)
  notice()
  try {
    const answer = await api.ask(current, text, event => showProgress(body, event))
    current.turns.push({ question: text, answer })
    save(true)
    await showAnswer(body, answer)
  } catch (error) {
    if (error.status === 404) forgetFile()
    const message = body.querySelector(".pending")
    message.className = "error"
    message.textContent = error.message
  } finally {
    setBusy(false)
    question.focus()
    scrollDown()
  }
}
openChat(current)
