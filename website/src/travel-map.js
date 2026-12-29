import "./style.css"
import { getTravelMapData } from "./travel-data.js"

const mapData = getTravelMapData()

const summaryEl = document.getElementById("travel-summary")
if (summaryEl) {
  summaryEl.textContent = `${mapData.visitedCount} countries & territories visited`
}

const buttons = Array.from(document.querySelectorAll(".view-btn"))
const panel3d = document.getElementById("map-3d")
const panel2d = document.getElementById("map-2d")
const hintEl = document.getElementById("map-hint")

const HINTS = {
  "3d": "Drag to rotate · Scroll to zoom · Hover for details",
  "2d": "Scroll to zoom · Drag to pan · Hover for details",
}

const controllers = {
  "3d": null,
  "2d": null,
}

const loaders = {
  "3d": async () => {
    const { createGlobeView } = await import("./globe-view.js")
    return createGlobeView(panel3d, mapData)
  },
  "2d": async () => {
    const { createEChartsView } = await import("./echarts-view.js")
    return createEChartsView(panel2d, mapData)
  },
}

let activeView = null
let switchToken = 0

async function setView(view, updateUrl = true) {
  const nextView = view === "2d" ? "2d" : "3d"
  if (nextView === activeView) return
  activeView = nextView
  const token = ++switchToken

  buttons.forEach((btn) => {
    const selected = btn.dataset.view === nextView
    btn.classList.toggle("is-active", selected)
    btn.setAttribute("aria-selected", String(selected))
  })

  panel3d?.classList.toggle("is-hidden", nextView !== "3d")
  panel2d?.classList.toggle("is-hidden", nextView !== "2d")

  if (hintEl) {
    hintEl.textContent = HINTS[nextView]
  }

  if (updateUrl) {
    const url = new URL(window.location.href)
    url.searchParams.set("view", nextView)
    window.history.replaceState({}, "", url)
  }

  const otherView = nextView === "3d" ? "2d" : "3d"
  controllers[otherView]?.hide()

  if (!controllers[nextView]) {
    const controller = await loaders[nextView]()
    controllers[nextView] = controller
    if (token !== switchToken) {
      controller.hide()
      return
    }
  }

  controllers[nextView].show()
}

buttons.forEach((btn) => {
  btn.addEventListener("click", () => {
    setView(btn.dataset.view)
  })
})

const params = new URLSearchParams(window.location.search)
const initialView = params.get("view") === "2d" ? "2d" : "3d"
setView(initialView, false)
