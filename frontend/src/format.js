// `timeZone` is optional: without it, the computer's own time zone is used.

/** Time only, e.g. "05:36". */
export const clockTime = (value, timeZone) =>
  new Date(value).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', timeZone })

/** Date and time, e.g. "Wed 9 Dec, 04:18". */
export const localTime = (value, timeZone) =>
  new Date(value).toLocaleString(undefined, {
    weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone,
  })

export const TYPE_LABELS = {
  PAYLOAD: 'Satellite',
  'ROCKET BODY': 'Rocket body',
  DEBRIS: 'Debris',
  UNKNOWN: 'Unidentified',
}
