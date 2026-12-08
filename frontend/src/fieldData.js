// Real Sentinel-2 pictures of one small square, and how green it is.
// Microsoft's Planetary Computer (free, no account) cuts out the square for us,
// so only a few kilobytes are downloaded for each date. Our backend passes the requests on.
const API = '/api/pictures'
const METRES_PER_DEGREE = 111_320
// Scene classes that show the ground: plants, bare soil, water, unclassified.
const CLEAR = '((SCL>=4)&(SCL<=7))'

/** "17.3912, 78.4871" (as copied from a map) -> a place, or null. */
export function parsePlace(text) {
  const match = text.trim().match(/^(-?\d+(?:\.\d+)?)[°\s]*[,\s]\s*(-?\d+(?:\.\d+)?)°?$/)
  if (!match) return null
  const [latitude, longitude] = [Number(match[1]), Number(match[2])]
  return Math.abs(latitude) <= 85 && Math.abs(longitude) <= 180 ? { latitude, longitude } : null
}

/** The place `east` and `north` metres away. */
export function movePlace({ latitude, longitude }, east, north) {
  return {
    latitude: +(latitude + north / METRES_PER_DEGREE).toFixed(5),
    longitude: +(
      longitude + east / (METRES_PER_DEGREE * Math.cos((latitude * Math.PI) / 180))
    ).toFixed(5),
  }
}

function bounds(place, size) {
  const southWest = movePlace(place, -size / 2, -size / 2)
  const northEast = movePlace(place, size / 2, size / 2)
  return [southWest.longitude, southWest.latitude, northEast.longitude, northEast.latitude]
}

function square(place, size) {
  const [west, south, east, north] = bounds(place, size)
  return {
    type: 'Polygon',
    coordinates: [[[west, south], [east, south], [east, north], [west, north], [west, south]]],
  }
}

async function post(url, body, signal) {
  let response
  try {
    response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new Error('Could not reach the app on your computer. Is it still running?')
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => null)
    throw new Error(problem?.detail ?? 'The backend is not responding. Is it running?')
  }
  return response.json()
}

/** The days with a picture since `from`, newest first: [{ day, time, items }]. */
export async function listDays(place, size, from, signal) {
  const found = await post(
    `${API}/search`,
    {
      intersects: square(place, size),
      datetime: `${from.toISOString()}/..`,
      limit: 500,
      sortby: [{ field: 'datetime', direction: 'desc' }],
      fields: {
        include: ['id', 'properties.datetime', 'properties.eo:cloud_cover', 'properties.s2:processing_baseline'],
      },
    },
    signal,
  )
  return groupDays(found.features)
}

export function groupDays(features) {
  const days = new Map()
  for (const { id, properties } of features) {
    const day = properties.datetime.slice(0, 10)
    if (!days.has(day)) days.set(day, { day, time: Date.parse(properties.datetime), items: [] })
    days.get(day).items.push({
      id,
      cloud: properties['eo:cloud_cover'],
      baseline: Number(properties['s2:processing_baseline']),
    })
  }
  // Tiles overlap, so a day can have several. The least cloudy one is tried first.
  for (const { items } of days.values()) items.sort((a, b) => a.cloud - b.cloud)
  return [...days.values()]
}

/** Since processing version 4, 1000 is added to every brightness value in the files. */
export function greennessFormula(baseline) {
  const added = baseline >= 4 ? 2000 : 0
  return `where(${CLEAR},1,0);where(${CLEAR},(B08-B04)/(B08+B04-${added}.0),0)`
}

/** Turns the service's two averages into { clear, ndvi }. */
export function readGreenness(statistics) {
  const [mask, values] = Object.values(statistics)
  if (mask.valid_percent < 99) return null // the square runs off the edge of this tile
  const clear = mask.mean
  return { clear, ndvi: clear > 0 ? values.mean / clear : null }
}

/** How much of the square is cloud free on one day, and how green it is. */
export async function measure(day, place, size, signal) {
  for (const item of day.items) {
    const query = new URLSearchParams({
      item: item.id,
      expression: greennessFormula(item.baseline),
    })
    const result = await post(
      `${API}/statistics?${query}`,
      { type: 'Feature', properties: {}, geometry: square(place, size) },
      signal,
    )
    const reading = readGreenness(result.properties.statistics)
    if (reading) return { ...reading, item: item.id, day: day.day, time: day.time }
  }
  return null
}

export function pictureUrl(item, place, size) {
  const box = bounds(place, size).map((value) => value.toFixed(6))
  return `${API}/crop/${box}.png?item=${item}`
}

/** A rough everyday meaning of the greenness number (NDVI). */
export function meaning(ndvi) {
  if (ndvi < 0) return 'Water'
  if (ndvi < 0.2) return 'Bare soil, buildings or dry ground'
  if (ndvi < 0.4) return 'Thin, young or dry plants'
  if (ndvi < 0.6) return 'Healthy plants'
  return 'Thick, very green plants'
}
