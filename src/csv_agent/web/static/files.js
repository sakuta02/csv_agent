import { upload } from "./api.js"
import { byId } from "./view.js"

export async function uploadFile(source) {
  if (source !== "example") return upload(source)
  const response = await fetch("/static/orders.csv")
  if (!response.ok) throw new Error("Не удалось открыть пример.")
  return upload(new File([await response.blob()], "orders.csv"))
}

export function bindFiles(changeFile) {
  const input = byId("csv")
  input.onchange = () => {
    if (input.files.length) changeFile(input.files[0])
    input.value = ""
  }
  byId("upload").onclick = byId("choose").onclick = byId("add").onclick = () => input.click()
  byId("example").onclick = () => changeFile("example")
  byId("remove").onclick = () => changeFile(null)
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
}
