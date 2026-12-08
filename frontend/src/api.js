async function getJson(url, options) {
  const response = await fetch(url, options)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : null
    throw new Error(detail ?? 'The backend is not responding. Is it running?')
  }
  return response.json()
}

// `kind` is 'active' (working satellites), 'debris' (everything else) or 'all'.
export const searchSatellites = (query, kind = 'active', signal) =>
  getJson(`/api/satellites?q=${encodeURIComponent(query)}&kind=${kind}`, { signal })

export const fetchSatellite = (id) => getJson(`/api/satellites/${id}`)

export const fetchCatalog = (kind) => getJson(`/api/catalog?kind=${kind}`)

export const fetchApproaches = (id, hours, thresholdKm, signal) =>
  getJson(`/api/satellites/${id}/approaches?hours=${hours}&threshold_km=${thresholdKm}`, { signal })

export const fetchChanges = (id, signal) => getJson(`/api/satellites/${id}/changes`, { signal })

export const fetchReentry = () => getJson('/api/reentry')

export const fetchWatchlist = () => getJson('/api/watchlist')
export const addWatch = (id) => getJson(`/api/watchlist/${id}`, { method: 'PUT' })
export const removeWatch = (id) => getJson(`/api/watchlist/${id}`, { method: 'DELETE' })
export const markAlertsSeen = () => getJson('/api/watchlist/seen', { method: 'POST' })
export const checkWatchlist = () => getJson('/api/watchlist/check', { method: 'POST' })

export const fetchNavigation = () => getJson('/api/navigation')
export const fetchAsteroids = () => getJson('/api/asteroids')
