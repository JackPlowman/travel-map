import { feature } from "topojson-client"
import worldAtlas from "world-atlas/countries-110m.json"

// Exact Natural Earth 50m polygons for visited countries omitted from 110m,
// avoiding the ~10x vertex overhead of bundling the full 50m world dataset.
const SUPPLEMENTAL_FEATURES = [
  {
    type: "Feature",
    id: "470",
    properties: { name: "Malta" },
    geometry: {
      type: "MultiPolygon",
      coordinates: [
        [
          [
            [14.567545675456756, 35.85257038211009],
            [14.531545315453172, 35.819586316488184],
            [14.437944379443792, 35.82132231994197],
            [14.351543515435168, 35.87166642010172],
            [14.351543515435168, 35.97756263078257],
            [14.448744487444884, 35.956730589337155],
            [14.538745387453872, 35.88555444773199],
            [14.567545675456756, 35.85257038211009],
          ],
        ],
        [
          [
            [14.311943119431191, 36.02790673094232],
            [14.254342543425452, 36.01228269985826],
            [14.19314193141932, 36.04179475857261],
            [14.178741787417891, 36.06089079656424],
            [14.261542615426151, 36.076514827648296],
            [14.304743047430492, 36.06262680001802],
            [14.31914319143192, 36.03658674821125],
            [14.311943119431191, 36.02790673094232],
          ],
        ],
      ],
    },
  },
  {
    type: "Feature",
    id: "702",
    properties: { name: "Singapore" },
    geometry: {
      type: "Polygon",
      coordinates: [
        [
          [103.97083970839708, 1.3321417036045489],
          [103.81963819638196, 1.2661735723607421],
          [103.65043650436508, 1.3251976897894053],
          [103.70443704437048, 1.4241498866551296],
          [103.81963819638196, 1.446717931554332],
          [103.90963909639095, 1.4154698693862002],
          [103.96003960039599, 1.3929018244870122],
          [103.99603996039963, 1.3651257692264522],
          [103.97083970839708, 1.3321417036045489],
        ],
      ],
    },
  },
]

// Codes - https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2
export const places = [
  // North America
  "US", // United States

  // Europe
  "CY", // Cyprus
  "ES", // Spain
  "FR", // France
  "GB", // United Kingdom
  "GR", // Greece
  "IT", // Italy
  "MT", // Malta
  "NO", // Norway
  "PT", // Portugal
  "TR", // Turkey

  // Asia
  "CN", // China
  "SG", // Singapore

  // Oceania
  "AU", // Australia
]

// ISO 3166-1 alpha-2 to zero-padded 3-digit numeric code (matches world-atlas IDs)
export const ISO_A2_TO_NUMERIC = {
  AF: "004",
  AL: "008",
  DZ: "012",
  AO: "024",
  AQ: "010",
  AR: "032",
  AM: "051",
  AU: "036",
  AT: "040",
  AZ: "031",
  BS: "044",
  BH: "048",
  BD: "050",
  BY: "112",
  BE: "056",
  BZ: "084",
  BJ: "204",
  BT: "064",
  BO: "068",
  BA: "070",
  BW: "072",
  BR: "076",
  BN: "096",
  BG: "100",
  BF: "854",
  BI: "108",
  KH: "116",
  CM: "120",
  CA: "124",
  CF: "140",
  TD: "148",
  CL: "152",
  CN: "156",
  CO: "170",
  CG: "178",
  CD: "180",
  CR: "188",
  CI: "384",
  HR: "191",
  CU: "192",
  CY: "196",
  CZ: "203",
  DK: "208",
  DJ: "262",
  DO: "214",
  EC: "218",
  EG: "818",
  SV: "222",
  GQ: "226",
  ER: "232",
  EE: "233",
  SZ: "748",
  ET: "231",
  FK: "238",
  FJ: "242",
  FI: "246",
  FR: "250",
  GA: "266",
  GM: "270",
  GE: "268",
  DE: "276",
  GH: "288",
  GR: "300",
  GL: "304",
  GT: "320",
  GN: "324",
  GW: "624",
  GY: "328",
  HT: "332",
  HN: "340",
  HK: "344",
  HU: "348",
  IS: "352",
  IN: "356",
  ID: "360",
  IR: "364",
  IQ: "368",
  IE: "372",
  IL: "376",
  IT: "380",
  JM: "388",
  JP: "392",
  JO: "400",
  KZ: "398",
  KE: "404",
  KP: "408",
  KR: "410",
  KW: "414",
  KG: "417",
  LA: "418",
  LV: "428",
  LB: "422",
  LS: "426",
  LR: "430",
  LY: "434",
  LI: "438",
  LT: "440",
  LU: "442",
  MO: "446",
  MG: "450",
  MW: "454",
  MY: "458",
  MV: "462",
  ML: "466",
  MT: "470",
  MR: "478",
  MU: "480",
  MX: "484",
  MD: "498",
  MC: "492",
  MN: "496",
  ME: "499",
  MA: "504",
  MZ: "508",
  MM: "104",
  NA: "516",
  NP: "524",
  NL: "528",
  NC: "540",
  NZ: "554",
  NI: "558",
  NE: "562",
  NG: "566",
  MK: "807",
  NO: "578",
  OM: "512",
  PK: "586",
  PS: "275",
  PA: "591",
  PG: "598",
  PY: "600",
  PE: "604",
  PH: "608",
  PL: "616",
  PT: "620",
  PR: "630",
  QA: "634",
  RO: "642",
  RU: "643",
  RW: "646",
  SA: "682",
  SN: "686",
  RS: "688",
  SC: "690",
  SL: "694",
  SG: "702",
  SK: "703",
  SI: "705",
  SB: "090",
  SO: "706",
  ZA: "710",
  SS: "728",
  ES: "724",
  LK: "144",
  SD: "729",
  SR: "740",
  SE: "752",
  CH: "756",
  SY: "760",
  TW: "158",
  TJ: "762",
  TZ: "834",
  TH: "764",
  TL: "626",
  TG: "768",
  TT: "780",
  TN: "788",
  TR: "792",
  TM: "795",
  UG: "800",
  UA: "804",
  AE: "784",
  GB: "826",
  US: "840",
  UY: "858",
  UZ: "860",
  VU: "548",
  VA: "336",
  VE: "862",
  VN: "704",
  YE: "887",
  ZM: "894",
  ZW: "716",
}

// Coordinates ([lon, lat]) for visited places and common microstates/islands
export const PLACE_METADATA = {
  US: { name: "United States", coords: [-98.5795, 39.8283] },
  CY: { name: "Cyprus", coords: [33.3823, 35.1856], small: true },
  ES: { name: "Spain", coords: [-3.7038, 40.4168] },
  FR: { name: "France", coords: [2.2137, 46.2276] },
  GB: { name: "United Kingdom", coords: [-0.1276, 51.5072] },
  GR: { name: "Greece", coords: [21.8243, 39.0742] },
  IT: { name: "Italy", coords: [12.5674, 41.8719] },
  MT: { name: "Malta", coords: [14.5146, 35.8989], small: true },
  NO: { name: "Norway", coords: [8.4689, 60.472] },
  PT: { name: "Portugal", coords: [-8.2245, 39.3999] },
  TR: { name: "Turkey", coords: [35.2433, 38.9637] },
  CN: { name: "China", coords: [104.1954, 35.8617] },
  SG: { name: "Singapore", coords: [103.8198, 1.3521], small: true },
  AU: { name: "Australia", coords: [133.7751, -25.2744] },
  // Common microstates/territories for easy future additions
  VA: { name: "Vatican City", coords: [12.4534, 41.9029], small: true },
  MC: { name: "Monaco", coords: [7.4246, 43.7384], small: true },
  LU: { name: "Luxembourg", coords: [6.1296, 49.8153], small: true },
  HK: { name: "Hong Kong", coords: [114.1694, 22.3193], small: true },
  MO: { name: "Macao", coords: [113.5439, 22.1987], small: true },
  MV: { name: "Maldives", coords: [73.2207, 3.2028], small: true },
  BH: { name: "Bahrain", coords: [50.5577, 26.0667], small: true },
  QA: { name: "Qatar", coords: [51.1839, 25.3548], small: true },
  SC: { name: "Seychelles", coords: [55.492, -4.6796], small: true },
  MU: { name: "Mauritius", coords: [57.5522, -20.3484], small: true },
}

const NUMERIC_TO_ISO_A2 = Object.fromEntries(
  Object.entries(ISO_A2_TO_NUMERIC).map(([a2, num]) => [num, a2])
)

const HOME_CODE = "GB"

export function escapeHtml(value) {
  return String(value).replace(
    /[&<>"']/g,
    (ch) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[ch]
  )
}

function ringHasAntimeridianJump(ring) {
  for (let i = 1; i < ring.length; i++) {
    if (Math.abs(ring[i][0] - ring[i - 1][0]) > 180) {
      return true
    }
  }
  return false
}

// Splits a ring that crosses the ±180° antimeridian into separate East/West rings
// so 2D projections (Apache ECharts) do not draw horizontal wrap-around lines.
function splitAntimeridianRing(ring) {
  if (!ringHasAntimeridianJump(ring)) return [ring]

  const west = []
  const east = []

  const addPoint = (target, pt) => {
    const prev = target[target.length - 1]
    if (!prev || prev[0] !== pt[0] || prev[1] !== pt[1]) {
      target.push(pt)
    }
  }

  for (let i = 0; i < ring.length; i++) {
    const cur = ring[i]
    const curLon = cur[0]
    const curLat = cur[1]

    if (i > 0) {
      const prev = ring[i - 1]
      const prevLon = prev[0]
      const prevLat = prev[1]
      const diff = curLon - prevLon

      if (Math.abs(diff) > 180) {
        // Interpolate crossing latitude on the ±180° meridian
        const wrappedDiff = diff > 0 ? diff - 360 : diff + 360
        const distToSeam = prevLon >= 0 ? 180 - prevLon : -180 - prevLon
        const t = wrappedDiff === 0 ? 0.5 : Math.abs(distToSeam / wrappedDiff)
        const crossLat =
          prevLat + (curLat - prevLat) * Math.max(0, Math.min(1, t))

        if (prevLon >= 0) {
          addPoint(east, [180, crossLat])
          addPoint(west, [-180, crossLat])
        } else {
          addPoint(west, [-180, crossLat])
          addPoint(east, [180, crossLat])
        }
      }
    }

    if (curLon === 180) {
      addPoint(east, cur)
    } else if (curLon === -180) {
      addPoint(west, cur)
    } else if (curLon > 0) {
      addPoint(east, cur)
    } else {
      addPoint(west, cur)
    }
  }

  const out = []
  for (const part of [west, east]) {
    if (part.length >= 3) {
      const first = part[0]
      const last = part[part.length - 1]
      if (first[0] !== last[0] || first[1] !== last[1]) {
        part.push([first[0], first[1]])
      }
      if (part.length >= 4) {
        out.push(part)
      }
    }
  }
  return out.length > 0 ? out : [ring]
}

function splitAntimeridianGeometry(geometry) {
  if (!geometry) return geometry
  if (geometry.type === "Polygon") {
    const outer = geometry.coordinates[0]
    if (!ringHasAntimeridianJump(outer)) return geometry
    const splitOuters = splitAntimeridianRing(outer)
    return {
      type: "MultiPolygon",
      coordinates: splitOuters.map((ring) => [ring]),
    }
  }
  if (geometry.type === "MultiPolygon") {
    let changed = false
    const resultPolys = []
    for (const poly of geometry.coordinates) {
      const outer = poly[0]
      if (ringHasAntimeridianJump(outer)) {
        changed = true
        for (const ring of splitAntimeridianRing(outer)) {
          resultPolys.push([ring])
        }
      } else {
        resultPolys.push(poly)
      }
    }
    return changed
      ? { type: "MultiPolygon", coordinates: resultPolys }
      : geometry
  }
  return geometry
}

export function getTravelMapData() {
  const visitedSet = new Set(places.map((code) => code.toUpperCase()))
  const visitedNumericSet = new Set(
    [...visitedSet].map((code) => ISO_A2_TO_NUMERIC[code]).filter(Boolean)
  )

  const geo = feature(worldAtlas, worldAtlas.objects.countries)
  const existingIds = new Set(
    geo.features.map((item) => String(item.id ?? "").padStart(3, "0"))
  )
  const rawFeatures = [
    ...geo.features,
    ...SUPPLEMENTAL_FEATURES.filter((item) => !existingIds.has(item.id)),
  ]
  const seenNames = new Set()

  const globeFeatures = rawFeatures.map((item, index) => {
    const numericId = String(item.id ?? "").padStart(3, "0")
    const isoA2 = NUMERIC_TO_ISO_A2[numericId] ?? null

    // ECharts matches series data strictly by properties.name, so guarantee uniqueness
    let name = item.properties?.name || isoA2 || `Region ${numericId || index}`
    if (seenNames.has(name)) {
      name = `${name} (${numericId || index})`
    }
    seenNames.add(name)

    const visited = visitedNumericSet.has(numericId)
    return {
      ...item,
      id: numericId,
      properties: {
        ...item.properties,
        name,
        isoA2,
        visited,
      },
    }
  })

  // Exclude Antarctica ("010") and split ±180° seam-crossing polygons for clean 2D framing
  const map2dGeoJson = {
    type: "FeatureCollection",
    features: globeFeatures
      .filter((f) => f.id !== "010")
      .map((f) => ({
        ...f,
        geometry: splitAntimeridianGeometry(f.geometry),
      })),
  }

  // Great-circle arcs from home base (GB) to other visited destinations
  const home = PLACE_METADATA[HOME_CODE]
  const travelArcs = home
    ? [...visitedSet]
        .filter((code) => code !== HOME_CODE && PLACE_METADATA[code])
        .map((code) => {
          const dest = PLACE_METADATA[code]
          return {
            startLat: home.coords[1],
            startLng: home.coords[0],
            endLat: dest.coords[1],
            endLng: dest.coords[0],
            label: `${home.name} → ${dest.name}`,
          }
        })
    : []

  return {
    globeFeatures,
    map2dGeoJson,
    travelArcs,
    visitedCount: visitedSet.size,
  }
}
