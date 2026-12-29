import { MapChart } from "echarts/charts"
import {
  GeoComponent,
  TooltipComponent,
  VisualMapComponent,
} from "echarts/components"
import * as echarts from "echarts/core"
import { CanvasRenderer } from "echarts/renderers"
import { escapeHtml } from "./travel-data.js"

echarts.use([
  MapChart,
  GeoComponent,
  TooltipComponent,
  VisualMapComponent,
  CanvasRenderer,
])

let mapRegistered = false

const DEG = Math.PI / 180
// When a custom projection is set, ECharts disables longitude/latitude Y inversion
// so -y is North (top) and +y is South (bottom).
const MILLER_PROJECTION = {
  project([lon, lat]) {
    const clampedLat = Math.max(-85, Math.min(85, lat))
    return [
      lon * DEG,
      -1.25 * Math.log(Math.tan(Math.PI / 4 + 0.4 * clampedLat * DEG)),
    ]
  },
  unproject([x, y]) {
    return [
      x / DEG,
      (2.5 * (Math.atan(Math.exp(-0.8 * y)) - Math.PI / 4)) / DEG,
    ]
  },
}

function getThemePalette(isLight) {
  if (isLight) {
    return {
      background: "#f1f5f9",
      unvisited: "#dbe2ea",
      border: "#ffffff",
      visited: "#16a34a",
      emphasisVisited: "#22c55e",
      emphasisUnvisited: "#cbd5e1",
      text: "#1e293b",
      mutedText: "#475569",
      tooltipBg: "rgba(255, 255, 255, 0.96)",
      tooltipBorder: "#cbd5e1",
      legendBg: "rgba(255, 255, 255, 0.88)",
    }
  }
  return {
    background: "#181d27",
    unvisited: "#2d3548",
    border: "#141821",
    visited: "#10b981",
    emphasisVisited: "#34d399",
    emphasisUnvisited: "#3e4860",
    text: "#e2e8f0",
    mutedText: "#94a3b8",
    tooltipBg: "rgba(15, 23, 42, 0.95)",
    tooltipBorder: "rgba(16, 185, 129, 0.45)",
    legendBg: "rgba(15, 23, 42, 0.85)",
  }
}

export function createEChartsView(container, data) {
  if (!mapRegistered) {
    echarts.registerMap("world", data.map2dGeoJson)
    mapRegistered = true
  }

  const chart = echarts.init(container, null, { renderer: "canvas" })
  container.__echartsInstance = chart
  const lightMedia = window.matchMedia("(prefers-color-scheme: light)")

  const mapSeriesData = data.map2dGeoJson.features.map((feat) => ({
    name: feat.properties.name,
    value: feat.properties.visited ? 1 : 0,
  }))

  function buildOption(isLight) {
    const p = getThemePalette(isLight)
    return {
      backgroundColor: p.background,
      tooltip: {
        trigger: "item",
        backgroundColor: p.tooltipBg,
        borderColor: p.tooltipBorder,
        borderWidth: 1,
        textStyle: {
          color: p.text,
          fontSize: 13,
        },
        formatter(params) {
          const isVisited = params.value === 1
          const status = isVisited ? "Visited" : "Not visited"
          const dotColor = isVisited ? p.visited : p.mutedText
          return `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${dotColor};margin-right:6px;"></span><strong>${escapeHtml(params.name)}</strong> &mdash; ${status}`
        },
      },
      visualMap: {
        type: "piecewise",
        left: 16,
        bottom: 16,
        orient: "horizontal",
        seriesIndex: 0,
        backgroundColor: p.legendBg,
        borderColor: p.tooltipBorder,
        borderWidth: 1,
        padding: [8, 12],
        borderRadius: 8,
        itemWidth: 12,
        itemHeight: 12,
        itemGap: 14,
        textStyle: {
          color: p.text,
          fontSize: 12,
        },
        pieces: [
          { value: 1, label: "Visited", color: p.visited },
          { value: 0, label: "Not visited", color: p.unvisited },
        ],
      },
      geo: {
        map: "world",
        projection: MILLER_PROJECTION,
        roam: true,
        zoom: 1,
        layoutCenter: ["50%", "52%"],
        layoutSize: "96%",
        scaleLimit: {
          min: 1,
          max: 24,
        },
        itemStyle: {
          areaColor: p.unvisited,
          borderColor: p.border,
          borderWidth: 0.8,
        },
        emphasis: {
          label: { show: false },
          itemStyle: {
            areaColor: p.emphasisUnvisited,
          },
        },
      },
      series: [
        {
          name: "Travel Map",
          type: "map",
          geoIndex: 0,
          data: mapSeriesData,
          emphasis: {
            label: { show: false },
            itemStyle: {
              areaColor: p.emphasisVisited,
            },
          },
        },
      ],
    }
  }

  chart.setOption(buildOption(lightMedia.matches))

  function onThemeChange(event) {
    chart.setOption(buildOption(event.matches), true)
  }
  lightMedia.addEventListener("change", onThemeChange)

  const resizeObserver = new ResizeObserver(() => {
    const rect = container.getBoundingClientRect()
    if (rect.width > 0 && rect.height > 0) {
      chart.resize()
    }
  })
  resizeObserver.observe(container)

  return {
    show() {
      requestAnimationFrame(() => {
        const rect = container.getBoundingClientRect()
        if (rect.width > 0 && rect.height > 0) {
          chart.resize()
        }
      })
    },
    hide() {
      chart.dispatchAction({ type: "hideTip" })
    },
    resize() {
      chart.resize()
    },
    destroy() {
      resizeObserver.disconnect()
      lightMedia.removeEventListener("change", onThemeChange)
      delete container.__echartsInstance
      chart.dispose()
    },
  }
}
