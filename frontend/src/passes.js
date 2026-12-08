// When does a satellite rise above the horizon for someone on the ground?
import {
  degreesToRadians,
  ecfToLookAngles,
  eciToEcf,
  gstime,
  jday,
  propagate,
  shadowFraction,
  sunPos,
} from 'satellite.js'

const STEP_MS = 20_000
const AU_KM = 149_597_870.7
// The sky is dark enough once the Sun is this far below the horizon (civil twilight).
const DARK_SUN_ELEVATION = -6
const toDegrees = (radians) => (radians * 180) / Math.PI

function anglesTo(positionEci, observer, date) {
  const site = {
    latitude: degreesToRadians(observer.latitude),
    longitude: degreesToRadians(observer.longitude),
    height: 0,
  }
  return ecfToLookAngles(site, eciToEcf(positionEci, gstime(date)))
}

export function sunElevation(observer, date) {
  const { x, y, z } = sunPos(jday(date)).rsun
  const sun = { x: x * AU_KM, y: y * AU_KM, z: z * AU_KM }
  return toDegrees(anglesTo(sun, observer, date).elevation)
}

/** Elevation and azimuth in degrees as seen by the observer, or null. */
export function lookAt(satrec, observer, date) {
  const state = propagate(satrec, date)
  if (!state?.position) return null
  const { elevation, azimuth, rangeSat } = anglesTo(state.position, observer, date)
  if (!Number.isFinite(elevation)) return null
  return { elevation: toDegrees(elevation), azimuth: toDegrees(azimuth), distanceKm: rangeSat }
}

function sunlit(satrec, date) {
  const position = propagate(satrec, date)?.position
  return Boolean(position) && shadowFraction(sunPos(jday(date)).rsun, position) <= 0.5
}

/** Where the satellite is in your sky at one moment, and whether you can see it. */
export function skyAt(satrec, observer, date, minElevation = 10) {
  const view = lookAt(satrec, observer, date) ?? { elevation: -90, azimuth: 0, distanceKm: 0 }
  let status = 'You can see it now'
  if (view.elevation < 0) status = 'Not up yet or already gone'
  else if (sunElevation(observer, date) > DARK_SUN_ELEVATION) status = 'Sky too bright to see it'
  else if (!sunlit(satrec, date)) status = "In Earth's shadow, so you cannot see it"
  else if (view.elevation < minElevation) status = 'Very low, hard to see'
  return { ...view, status, visible: status === 'You can see it now' }
}

/** The times (ms) at which the pass around [start, end] rises above and sets below the horizon. */
export function horizonWindow(satrec, observer, start, end) {
  const walk = (time, step) => {
    // At most 20 minutes each way, in case the satellite never sets.
    for (let i = 0; i < 240; i++) {
      if (!(lookAt(satrec, observer, new Date(time))?.elevation > 0)) break
      time += step
    }
    return time
  }
  return { rise: walk(start, -5000), set: walk(end, 5000) }
}

export function compass(azimuth) {
  const names = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
  return names[Math.round(azimuth / 45) % 8]
}

const COMPASS_NAMES = {
  N: 'north', NE: 'north-east', E: 'east', SE: 'south-east',
  S: 'south', SW: 'south-west', W: 'west', NW: 'north-west',
}
export const compassName = (azimuth) => COMPASS_NAMES[compass(azimuth)]

/**
 * Can the pass be seen by eye? It needs a dark sky and sunlight on the satellite.
 * Returns { visible: { start, end, maxElevation } } or { hidden: 'daylight' | 'shadow' }.
 */
export function visibility(satrec, observer, pass) {
  let visible = null
  let darkSky = false
  for (let time = pass.start; time <= pass.end; time += 5000) {
    const date = new Date(time)
    if (sunElevation(observer, date) > DARK_SUN_ELEVATION) continue
    darkSky = true
    if (!sunlit(satrec, date)) continue
    const elevation = lookAt(satrec, observer, date).elevation
    visible ??= { start: time, end: time, peak: time, maxElevation: elevation }
    visible.end = time
    if (elevation > visible.maxElevation) Object.assign(visible, { peak: time, maxElevation: elevation })
  }
  if (visible) return { visible }
  return { hidden: darkSky ? 'shadow' : 'daylight' }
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
    passes: passes.map((p) => ({
      ...p,
      from: direction(p.start),
      to: direction(p.end),
      ...visibility(satrec, observer, p),
    })),
  }
}
