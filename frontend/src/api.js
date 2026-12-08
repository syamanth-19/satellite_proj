async function getJson(url, signal) {
  const response = await fetch(url, { signal })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : null
    throw new Error(detail ?? 'The backend is not responding. Is it running?')
  }
  return response.json()
}

export const searchSatellites = (query, signal) =>
  getJson(`/api/satellites?q=${encodeURIComponent(query)}`, signal)

export const fetchCatalog = () => getJson('/api/catalog')

export const fetchApproaches = (id, hours, thresholdKm, signal) =>
  getJson(`/api/satellites/${id}/approaches?hours=${hours}&threshold_km=${thresholdKm}`, signal)
