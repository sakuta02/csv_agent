import { byId, element } from "./view.js"

const key = "csv-agent.chats.v1"

export function emptyChat() {
  return { file: null, turns: [] }
}

function load() {
  try {
    const saved = JSON.parse(localStorage.getItem(key))
    if (saved?.items?.[saved.active]) return saved
  } catch {
    byId("storage-warning").hidden = false
  }
  return { items: [emptyChat()], active: 0 }
}

const saved = load()
export const chats = saved.items
export let current = chats[saved.active]

export function select(chat) {
  current = chat
  if (!chats.includes(chat)) chats.unshift(chat)
  save()
}

export function save(updated = false) {
  if (updated) {
    chats.splice(chats.indexOf(current), 1)
    chats.unshift(current)
  }
  try {
    localStorage.setItem(key, JSON.stringify({ items: chats, active: chats.indexOf(current) }))
    byId("storage-warning").hidden = true
  } catch {
    byId("storage-warning").hidden = false
  }
}

export function title(chat) {
  return chat.turns[0]?.question || chat.file?.name || "Новый чат"
}

export function showChats(open, remove) {
  byId("title").textContent = title(current)
  byId("chats").replaceChildren()
  for (const chat of chats) {
    const row = document.createElement("div")
    const button = document.createElement("button")
    button.title = title(chat)
    button.append(element("span", button.title))
    if (chat === current) button.setAttribute("aria-current", "page")
    button.onclick = () => open(chat)
    const close = element("button", "×")
    close.className = "delete"
    close.title = "Удалить чат"
    close.setAttribute("aria-label", "Удалить чат " + button.title)
    close.onclick = () => remove(chat)
    row.append(button, close)
    byId("chats").append(row)
  }
}
