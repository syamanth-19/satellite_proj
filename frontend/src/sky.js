// What can be seen by eye from one place over the coming nights?
import { toSatrec } from './orbit.js'
import { compassName, lookAt, predictPasses, sunElevation } from './passes.js'

// The data does not say how bright an object is, so these are listed by hand.
export const BRIGHT = {
  25544: { name: 'ISS (space station)', note: 'Very bright, easy to see' },
  48274: { name: 'Tiangong (Chinese space station)', note: 'Bright, easy to see' },
  20580: { name: 'Hubble Space Telescope', note: 'Fairly faint, needs a dark sky' },
}

const DAY_MS = 86_400_000

/** The visible part of each pass of one object, with where to look. */
export function visiblePasses(record, observer, from, days = 7) {
  const satrec = toSatrec(record)
  const view = (time) => {
    const { elevation, azimuth } = lookAt(satrec, observer, new Date(time))
    return { time, elevation, direction: compassName(azimuth) }
  }
  return predictPasses(satrec, observer, from, { days })
    .passes.filter((pass) => pass.visible && pass.visible.end > pass.visible.start)
    .map(({ visible }) => ({
      record,
      name: BRIGHT[record.NORAD_CAT_ID]?.name ?? record.OBJECT_NAME,
      start: view(visible.start),
      peak: view(visible.peak),
      end: view(visible.end),
    }))
}

/**
 * When the current night ends: the next time the sky turns bright again.
 * If it is daytime now, that is tomorrow morning.
 */
export function endOfTonight(observer, from) {
  const dark = (time) => sunElevation(observer, new Date(time)) <= -6
  const begin = from.getTime()
  let seenDark = dark(begin)
  for (let time = begin; time <= begin + 1.5 * DAY_MS; time += 600_000) {
    if (dark(time)) seenDark = true
    else if (seenDark) return time
  }
  return begin + DAY_MS // no darkness, or no daylight, near the poles
}
