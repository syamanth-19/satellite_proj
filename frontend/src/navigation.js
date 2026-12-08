// The navigation systems, and how well they cover one place.
import { toSatrec } from './orbit.js'
import { lookAt } from './passes.js'

export const SYSTEMS = {
  navic: { country: 'India', flag: '🇮🇳', name: 'NavIC', color: '#ff9933', shape: 'navic' },
  gps: { country: 'USA', flag: '🇺🇸', name: 'GPS', color: '#4d8dff', shape: 'square' },
  galileo: { country: 'Europe', flag: '🇪🇺', name: 'Galileo', color: '#b57bff', shape: 'triangle' },
  glonass: { country: 'Russia', flag: '🇷🇺', name: 'GLONASS', color: '#ff5d5d', shape: 'diamond' },
  beidou: { country: 'China', flag: '🇨🇳', name: 'BeiDou', color: '#ffe14d', shape: 'pentagon' },
  qzss: { country: 'Japan', flag: '🇯🇵', name: 'QZSS', color: '#ff7ac8', shape: 'hexagon' },
}

/** A name short enough for the globe, e.g. "GPS 22" or "BeiDou C19". */
export function shortName(system, name) {
  const inside = name.match(/\(([^)]*)\)/)?.[1]
  const before = name.replace(/\s*[([].*/, '')
  if (system === 'gps') {
    const prn = name.match(/PRN (\d+)/)?.[1]
    return prn ? `GPS ${prn}` : before
  }
  if (system === 'galileo') {
    const number = inside?.match(/GALILEO[- ](\w+)/)?.[1]
    return `Galileo ${number ?? before}`
  }
  if (system === 'glonass') return `GLONASS ${inside?.match(/^\w+$/)?.[0] ?? before.replace('COSMOS ', '')}`
  if (system === 'beidou') return `BeiDou ${inside?.match(/^C\d+$/)?.[0] ?? before.replace('BEIDOU-', '')}`
  return before // NavIC and QZSS names are already short
}

// Signals from satellites lower than this are usually blocked or distorted.
export const MASK_DEGREES = 10

export function prepare(systems) {
  return Object.fromEntries(
    Object.entries(systems).map(([key, records]) => [
      key,
      records.map((record) => ({ system: key, record, satrec: toSatrec(record) })),
    ]),
  )
}

/** The working satellites above the mask at one moment, with where each one is. */
export function visible(satellites, place, date) {
  return satellites.flatMap((satellite) => {
    if (satellite.record.working === false) return []
    const view = lookAt(satellite.satrec, place, date)
    return view && view.elevation >= MASK_DEGREES ? [{ ...satellite, ...view }] : []
  })
}

function invert(matrix) {
  const n = matrix.length
  const rows = matrix.map((row, i) => [...row, ...row.map((_, j) => Number(i === j))])
  for (let col = 0; col < n; col++) {
    let pivot = col
    for (let r = col + 1; r < n; r++) if (Math.abs(rows[r][col]) > Math.abs(rows[pivot][col])) pivot = r
    if (Math.abs(rows[pivot][col]) < 1e-9) return null
    ;[rows[col], rows[pivot]] = [rows[pivot], rows[col]]
    rows[col] = rows[col].map((value, _, row) => value / row[col])
    for (let r = 0; r < n; r++) {
      if (r === col) continue
      const factor = rows[r][col]
      rows[r] = rows[r].map((value, c) => value - factor * rows[col][c])
    }
  }
  return rows.map((row) => row.slice(n))
}

/**
 * Position dilution of precision: how much the satellites' arrangement magnifies errors.
 * Lower is better. Each system keeps its own clock, so each adds one unknown.
 * Returns null when there are too few satellites to find a position.
 */
export function pdop(seen) {
  const clocks = [...new Set(seen.map((s) => s.system))]
  if (seen.length < 3 + clocks.length) return null
  const rows = seen.map(({ system, elevation, azimuth }) => {
    const up = (elevation * Math.PI) / 180
    const around = (azimuth * Math.PI) / 180
    return [
      Math.cos(up) * Math.sin(around),
      Math.cos(up) * Math.cos(around),
      Math.sin(up),
      ...clocks.map((clock) => Number(clock === system)),
    ]
  })
  const size = rows[0].length
  const normal = Array.from({ length: size }, (_, i) =>
    Array.from({ length: size }, (_, j) => rows.reduce((sum, row) => sum + row[i] * row[j], 0)),
  )
  const inverse = invert(normal)
  if (!inverse) return null
  const value = Math.sqrt(inverse[0][0] + inverse[1][1] + inverse[2][2])
  return Number.isFinite(value) ? value : null
}

export function quality(value) {
  if (value === null) return 'No position fix'
  if (value <= 2) return 'Excellent'
  if (value <= 4) return 'Good'
  if (value <= 6) return 'Fair'
  return 'Poor'
}

/** Satellite count and PDOP every `minutes` for the coming hours. */
export function forecast(satellites, place, from, hours = 24, minutes = 15) {
  const points = []
  for (let i = 0; i <= (hours * 60) / minutes; i++) {
    const time = from.getTime() + i * minutes * 60_000
    const seen = visible(satellites, place, new Date(time))
    points.push({ time, count: seen.length, pdop: pdop(seen) })
  }
  return points
}

/** The best and worst moments: lowest and highest PDOP, a missing fix being worst. */
export function extremes(points) {
  const score = (p) => p.pdop ?? 1000 - p.count
  const sorted = [...points].sort((a, b) => score(a) - score(b))
  return { best: sorted[0], worst: sorted.at(-1) }
}
