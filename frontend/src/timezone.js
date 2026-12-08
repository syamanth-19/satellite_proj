// The time zone of a place on Earth, worked out offline.
import tzlookup from '@photostructure/tz-lookup'

export const zoneAt = ({ latitude, longitude }) => tzlookup(latitude, longitude)

/** e.g. "India Standard Time". */
export const zoneName = (timeZone, date = new Date()) =>
  new Intl.DateTimeFormat('en', { timeZone, timeZoneName: 'long' })
    .formatToParts(date)
    .find((part) => part.type === 'timeZoneName').value
