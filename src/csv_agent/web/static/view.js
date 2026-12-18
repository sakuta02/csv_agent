export const byId = id => document.getElementById(id)

export function element(tag, text) {
  const node = document.createElement(tag)
  node.textContent = text
  return node
}

export function preview(open) {
  byId("grid").hidden = !open
  byId("preview").setAttribute("aria-expanded", String(open))
}

export function showFile(file) {
  byId("file").hidden = !file
  byId("intro").hidden = !!file
  const table = byId("grid").querySelector("table")
  table.replaceChildren()
  if (!file) return

  byId("filename").textContent = byId("filename").title = file.name
  byId("size").textContent = "Строк: " + file.rows.toLocaleString("ru") + " · Столбцов: " + file.columns.length
  for (const [index, values] of [file.columns, ...file.preview].entries()) {
    const row = table.insertRow()
    for (const [i, value] of values.entries()) {
      const cell = element(index ? "td" : "th", value)
      if (/int|float/.test(file.types[i])) cell.className = "numeric"
      if (!index) cell.title = file.types[i]
      row.append(cell)
    }
  }
  preview(true)
}

export function resetChat(file) {
  byId("messages").replaceChildren()
  byId("suggestions").hidden = !file
  byId("suggestions").replaceChildren()
  if (!file) return
  const questions = ["Сколько строк в таблице?", "Сколько пропусков в каждом столбце?"]
  const index = file.types.findIndex(type => /int|float/.test(type))
  if (index >= 0) questions.push("Найди максимум в столбце «" + file.columns[index] + "»")
  for (const question of questions) byId("suggestions").append(element("button", question))
}

export function scrollDown() {
  byId("feed").scrollTop = byId("feed").scrollHeight
}

export function newQuestion(question) {
  byId("suggestions").hidden = true
  const user = element("p", question)
  user.className = "user"
  const agent = document.createElement("article")
  agent.className = "agent"
  const status = element("p", "Анализирую данные…")
  status.className = "pending"
  agent.append(status)
  byId("messages").append(user, agent)
  scrollDown()
  return agent
}
