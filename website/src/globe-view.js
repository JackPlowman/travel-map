import Globe from "globe.gl"
import { MeshPhongMaterial } from "three"
import { escapeHtml } from "./travel-data.js"

function formatTooltip(name, visited) {
  const safeName = escapeHtml(name)
  const badgeColor = visited ? "#4ade80" : "#94a3b8"
  const status = visited ? "Visited" : "Not visited"
  return `
    <div class="globe-tooltip">
      <span class="globe-tooltip-dot" style="background:${badgeColor}"></span>
      <strong>${safeName}</strong>
      <span class="globe-tooltip-status">${status}</span>
    </div>
  `
}

function isWebGLAvailable() {
  try {
    const canvas = document.createElement("canvas")
    return Boolean(
      window.WebGLRenderingContext &&
      (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    )
  } catch {
    return false
  }
}

export function createGlobeView(container, data) {
  let globe = null
  let resizeObserver = null
  let hoveredPolygon = null
  let active = false

  function updateSize() {
    if (!globe) return
    const rect = container.getBoundingClientRect()
    if (rect.width > 0 && rect.height > 0) {
      globe.width(rect.width).height(rect.height)
    }
  }

  function renderFallback() {
    container.innerHTML = ""
    const fallback = document.createElement("div")
    fallback.className = "map-fallback"
    fallback.innerHTML = `
      <p><strong>3D Globe unavailable</strong></p>
      <p>WebGL could not be initialized in this browser. Switch to the 2D Map view instead.</p>
    `
    container.appendChild(fallback)
  }

  try {
    if (!isWebGLAvailable()) {
      renderFallback()
    } else {
      const globeMaterial = new MeshPhongMaterial({
        color: "#0f172a",
        emissive: "#071024",
        emissiveIntensity: 0.4,
        shininess: 12,
      })

      globe = new Globe(container)
        .backgroundColor("rgba(0,0,0,0)")
        .showGlobe(true)
        .globeMaterial(globeMaterial)
        .showAtmosphere(true)
        .atmosphereColor("#38bdf8")
        .atmosphereAltitude(0.18)
        .polygonsData(data.globeFeatures)
        .polygonCapColor((feat) => {
          const visited = Boolean(feat.properties?.visited)
          if (feat === hoveredPolygon) {
            return visited ? "#4ade80" : "#475569"
          }
          return visited ? "rgba(34, 197, 94, 0.85)" : "#1f2937"
        })
        .polygonSideColor((feat) =>
          feat.properties?.visited
            ? "rgba(16, 185, 129, 0.45)"
            : "rgba(51, 65, 85, 0.25)"
        )
        .polygonStrokeColor((feat) =>
          feat.properties?.visited ? "#86efac" : "rgba(148, 163, 184, 0.22)"
        )
        .polygonAltitude((feat) => {
          if (!feat.properties?.visited) return 0.008
          return feat === hoveredPolygon ? 0.04 : 0.022
        })
        .polygonsTransitionDuration(200)
        .onPolygonHover((feat) => {
          hoveredPolygon = feat
          globe
            .polygonCapColor(globe.polygonCapColor())
            .polygonAltitude(globe.polygonAltitude())
        })
        .polygonLabel((feat) =>
          formatTooltip(
            feat.properties?.name || "Unknown",
            Boolean(feat.properties?.visited)
          )
        )
        .arcsData(data.travelArcs)
        .arcStartLat("startLat")
        .arcStartLng("startLng")
        .arcEndLat("endLat")
        .arcEndLng("endLng")
        .arcColor(() => [
          "rgba(56, 189, 248, 0.65)",
          "rgba(52, 211, 153, 0.85)",
        ])
        .arcDashLength(0.45)
        .arcDashGap(0.25)
        .arcDashAnimateTime(2600)
        .arcStroke(0.5)
        .pointOfView({ lat: 30, lng: 16, altitude: 2.1 })

      const controls = globe.controls()
      if (controls) {
        controls.autoRotate = true
        controls.autoRotateSpeed = 0.45
        controls.enableDamping = true
        controls.minDistance = 115
        controls.maxDistance = 480
        controls.addEventListener("start", () => {
          controls.autoRotate = false
        })
      }

      updateSize()
      active = true

      resizeObserver = new ResizeObserver(() => {
        if (active) {
          updateSize()
        }
      })
      resizeObserver.observe(container)
    }
  } catch (error) {
    renderFallback()
    console.warn("Failed to initialize Globe.gl view:", error)
  }

  return {
    show() {
      active = true
      if (globe) {
        globe.resumeAnimation()
        requestAnimationFrame(updateSize)
      }
    },
    hide() {
      active = false
      if (globe) {
        globe.pauseAnimation()
      }
    },
    resize: updateSize,
    destroy() {
      active = false
      resizeObserver?.disconnect()
      if (globe) {
        globe.pauseAnimation()
        globe._destructor?.()
        globe = null
      }
      container.innerHTML = ""
    },
  }
}
