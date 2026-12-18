import { element, scrollDown } from "./view.js"

const titles = {
  get_schema: "Структура таблицы",
  preview_data: "Просмотр строк",
  get_statistics: "Статистика столбцов",
  check_missing_values: "Проверка пропусков",
  get_unique_values: "Уникальные значения",
  execute_python: "Расчёт в pandas"
}

export function showProgress(body, event) {
  const status = body.querySelector("p")
  if (event.type === "status") status.textContent = event.text
  if (event.type === "running") status.textContent = (titles[event.name] || "Проверка запроса") + "…"
  if (event.type === "step") {
    const step = event.step
    const details = document.createElement("details")
    const label = titles[step.name] || "Вызов инструмента"
    const number = body.querySelectorAll("details").length + 1
    details.append(element("summary", number + ". " + label + (step.error ? " · ошибка" : "")))
    const args = step.arguments.code || JSON.stringify(step.arguments, null, 2)
    details.append(element("pre", step.name + "\n" + args), element("pre", step.error || step.result))
    if (step.error) details.className = "failed"
    status.before(details)
    status.textContent = "Проверяю результат…"
  }
  scrollDown()
}
