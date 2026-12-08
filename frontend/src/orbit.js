// Orbit maths: turns CelesTrak orbit data into positions using the SGP4 model.
import { degreesLat, degreesLong, eciToGeodetic, gstime, json2satrec, propagate } from 'satellite.js'

export const toSatrec = (record) => json2satrec(record)

export const periodMinutes = (record) => 1440 / record.MEAN_MOTION

/** Position at a given time, or null if the model cannot compute it (e.g. decayed). */
export function positionAt(satrec, date) {
  const state = propagate(satrec, date)
  if (!state?.position) return null

  const geo = eciToGeodetic(state.position, gstime(date))
  const { x, y, z } = state.velocity
  const result = {
    latitude: degreesLat(geo.latitude),
    longitude: degreesLong(geo.longitude),
    altitudeKm: geo.height,
    speedKmS: Math.hypot(x, y, z),
  }
  return Object.values(result).every(Number.isFinite) ? result : null
}

/** One full orbit centred on `date`, as a list of positions. */
export function orbitTrack(satrec, record, date, samples = 180) {
  const periodMs = periodMinutes(record) * 60_000
  const points = []
  for (let i = 0; i <= samples; i++) {
    const time = new Date(date.getTime() + (i / samples - 0.5) * periodMs)
    const point = positionAt(satrec, time)
    if (point) points.push(point)
  }
  return points
}
