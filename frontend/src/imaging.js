// When will an Earth-observation satellite next take a picture of one place?
// These cameras look straight down, so a place is in the picture when the satellite
// flies within half the picture width of it, in daylight.
import { degreesLat, degreesLong, eciToGeodetic, gstime, propagate } from 'satellite.js'
import { toSatrec } from './orbit.js'
import { sunElevation } from './passes.js'

const sentinel = { widthKm: 290, detail: '10 m', source: 'free from Copernicus' }
const landsat = { widthKm: 185, detail: '30 m', source: 'free from USGS' }

export const IMAGERS = {
  // 2A is an extra satellite now and skips some flights: 18 of 30 had a picture in our test.
  40697: { name: 'Sentinel-2A', ...sentinel, sometimes: true },
  42063: { name: 'Sentinel-2B', ...sentinel },
  60989: { name: 'Sentinel-2C', ...sentinel },
  39084: { name: 'Landsat 8', ...landsat },
  49260: { name: 'Landsat 9', ...landsat },
  41877: { name: 'Resourcesat-2A (ISRO)', widthKm: 141, detail: '24 m', source: 'from ISRO Bhoonidhi' },
}

const STEP_MS = 30_000
const EARTH_KM = 6371
const radians = (degrees) => (degrees * Math.PI) / 180

function distanceKm(a, b) {
  const h =
    Math.sin(radians(b.latitude - a.latitude) / 2) ** 2 +
    Math.cos(radians(a.latitude)) *
      Math.cos(radians(b.latitude)) *
      Math.sin(radians(b.longitude - a.longitude) / 2) ** 2
  return 2 * EARTH_KM * Math.asin(Math.sqrt(h))
}

function distanceBelow(satrec, place, time) {
  const date = new Date(time)
  const position = propagate(satrec, date)?.position
  if (!position) return Infinity
  const point = eciToGeodetic(position, gstime(date))
  const below = { latitude: degreesLat(point.latitude), longitude: degreesLong(point.longitude) }
  return distanceKm(place, below)
}

/** The daylight flights of one satellite that put `place` inside its picture. */
export function pictureTimes(satrec, widthKm, place, from, days) {
  const distance = (time) => distanceBelow(satrec, place, time)
  const found = []
  const end = from.getTime() + days * 86_400_000
  let before = distance(from.getTime() - STEP_MS)
  let here = distance(from.getTime())

  for (let time = from.getTime(); time <= end; time += STEP_MS) {
    const after = distance(time + STEP_MS)
    // A closest point near enough to be worth measuring exactly.
    if (here <= before && here < after && here < widthKm / 2 + 250) {
      let low = time - STEP_MS
      let high = time + STEP_MS
      while (high - low > 1000) {
        const third = (high - low) / 3
        if (distance(low + third) < distance(high - third)) high -= third
        else low += third
      }
      const best = Math.round((low + high) / 2)
      const offsetKm = distance(best)
      if (offsetKm <= widthKm / 2 && sunElevation(place, new Date(best)) > 10) {
        found.push({ time: best, offsetKm })
      }
    }
    before = here
    here = after
  }
  return found
}

/** The coming pictures from all the given satellites, soonest first. */
export function comingPictures(records, place, from = new Date(), days = 16) {
  return records
    .flatMap((record) => {
      const imager = IMAGERS[record.NORAD_CAT_ID]
      return pictureTimes(toSatrec(record), imager.widthKm, place, from, days).map((found) => ({
        ...found,
        ...imager,
        id: record.NORAD_CAT_ID,
        // Near the edge a small orbit difference decides whether you are in it.
        edge: found.offsetKm > imager.widthKm / 2 - 10,
      }))
    })
    .sort((a, b) => a.time - b.time)
}
