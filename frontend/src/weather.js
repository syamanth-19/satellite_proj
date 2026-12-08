// Cloud forecast from Open-Meteo (free for personal use, no account).
// The place is rounded to about 10 km before it is sent.
const HOUR_MS = 3_600_000
const cache = new Map() // "lat,lon" -> { at, promise }

export function fetchClouds({ latitude, longitude }) {
  const key = `latitude=${latitude.toFixed(1)}&longitude=${longitude.toFixed(1)}`
  const saved = cache.get(key)
  if (saved && Date.now() - saved.at < HOUR_MS) return saved.promise
  const url = `https://api.open-meteo.com/v1/forecast?${key}&hourly=cloud_cover&forecast_days=16&timeformat=unixtime`
  const promise = fetch(url, { signal: AbortSignal.timeout(15_000) }).then(async (response) => {
    if (!response.ok) throw new Error('The weather service did not answer.')
    const { hourly } = await response.json()
    return { times: hourly.time.map((t) => t * 1000), cloud: hourly.cloud_cover }
  })
  cache.set(key, { at: Date.now(), promise })
  promise.catch(() => cache.delete(key))
  return promise
}

/** The forecast for the hour nearest to `time`, or null if it does not reach that far. */
export function cloudAt(forecast, time) {
  if (!forecast?.times.length) return null
  const index = Math.round((time - forecast.times[0]) / HOUR_MS)
  const percent = forecast.cloud[index]
  if (percent == null) return null
  const label = percent < 30 ? 'Clear' : percent < 70 ? 'Partly cloudy' : 'Cloudy'
  return { percent, label }
}
