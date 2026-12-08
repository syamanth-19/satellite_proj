/** Time only, e.g. "05:36". */
export const clockTime = (value) =>
  new Date(value).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })

/** Date and time in the viewer's own time zone, e.g. "Wed 9 Dec, 04:18". */
export const localTime = (value) =>
  new Date(value).toLocaleString(undefined, {
    weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  })

export const TYPE_LABELS = {
  PAYLOAD: 'Satellite',
  'ROCKET BODY': 'Rocket body',
  DEBRIS: 'Debris',
  UNKNOWN: 'Unidentified',
}
