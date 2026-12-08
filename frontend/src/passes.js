// When does a satellite rise above the horizon for someone on the ground?
import { degreesToRadians, ecfToLookAngles, eciToEcf, gstime, propagate } from 'satellite.js'

const STEP_MS = 20_000
const toDegrees = (radians) => (radians * 180) / Math.PI

/** Elevation and azimuth in degrees as seen by the observer, or null. */
export function lookAt(satrec, observer, date) {
  const state = propagate(satrec, date)
  if (!state?.position) return null
  const site = {
    latitude: degreesToRadians(observer.latitude),
    longitude: degreesToRadians(observer.longitude),
    height: 0,
  }
  const { elevation, azimuth } = ecfToLookAngles(site, eciToEcf(state.position, gstime(date)))
  if (!Number.isFinite(elevation)) return null
  return { elevation: toDegrees(elevation), azimuth: toDegrees(azimuth) }
}

export function compass(azimuth) {
  const names = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
  return names[Math.round(azimuth / 45) % 8]
}

/**
 * Passes that reach at least `minElevation` degrees.
 * `alwaysUp` is true when the satellite never goes below it (e.g. geostationary).
 */
export function predictPasses(satrec, observer, from, { days = 3, minElevation = 10 } = {}) {
  const elevation = (time) => lookAt(satrec, observer, new Date(time))?.elevation ?? -90
  const above = (time) => elevation(time) >= minElevation

  // Narrow down the moment the satellite crosses the limit, to about a second.
  const crossing = (low, high) => {
    const startsAbove = above(low)
    while (high - low > 1000) {
      const middle = (low + high) / 2
      if (above(middle) === startsAbove) low = middle
      else high = middle
    }
    return high
  }

  const begin = from.getTime()
  const end = begin + days * 86_400_000
  const passes = []
  let pass = above(begin) ? { start: begin, peak: begin, maxElevation: elevation(begin) } : null
  let everBelow = !pass

  for (let time = begin + STEP_MS; time <= end; time += STEP_MS) {
    const current = elevation(time)
    if (current >= minElevation) {
      pass ??= { start: crossing(time - STEP_MS, time), peak: time, maxElevation: current }
      if (current > pass.maxElevation) Object.assign(pass, { peak: time, maxElevation: current })
    } else {
      everBelow = true
      if (pass) {
        passes.push({ ...pass, end: crossing(time - STEP_MS, time) })
        pass = null
      }
    }
  }
  if (pass) passes.push({ ...pass, end })

  if (!everBelow) return { alwaysUp: true, passes: [] }

  const direction = (time) => compass(lookAt(satrec, observer, new Date(time))?.azimuth ?? 0)
  return {
    alwaysUp: false,
    passes: passes.map((p) => ({ ...p, from: direction(p.start), to: direction(p.end) })),
  }
}
