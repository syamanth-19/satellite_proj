// A calendar file (.ics) that phones and computers can open, with a reminder.
const stamp = (time) => new Date(time).toISOString().replace(/[-:]|\.\d{3}/g, '')
const escape = (text) => String(text).replace(/[\;,]/g, '\\$&').replace(/\n/g, '\\n')

// The format limits each line to 75 bytes; longer ones continue after a space.
function fold(line) {
  const size = (text) => new TextEncoder().encode(text).length
  const parts = ['']
  for (const letter of line) {
    if (size(parts.at(-1) + letter) > 74) parts.push('')
    parts[parts.length - 1] += letter
  }
  return parts.join('\r\n ')
}

export const describe = ({ start, peak, end }) =>
  `Look ${start.direction}, ${Math.round(start.elevation)}° up. ` +
  `Highest ${Math.round(peak.elevation)}° in the ${peak.direction}. Ends in the ${end.direction}.`

export function calendarFile(passes, now = Date.now()) {
  const events = passes.flatMap((pass) => {
    const title = `Look up: ${pass.name}`
    return [
      'BEGIN:VEVENT',
      `UID:${pass.record.NORAD_CAT_ID}-${Math.round(pass.start.time / 60_000)}@satellite-tracker`,
      `DTSTAMP:${stamp(now)}`,
      `DTSTART:${stamp(pass.start.time)}`,
      `DTEND:${stamp(pass.end.time)}`,
      `SUMMARY:${escape(title)}`,
      `DESCRIPTION:${escape(describe(pass))}`,
      'BEGIN:VALARM',
      'ACTION:DISPLAY',
      `DESCRIPTION:${escape(title)}`,
      'TRIGGER:-PT10M',
      'END:VALARM',
      'END:VEVENT',
    ]
  })
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Satellite Tracker//EN', ...events, 'END:VCALENDAR']
  return lines.map(fold).join('\r\n') + '\r\n'
}

export function downloadCalendar(passes, name) {
  const url = URL.createObjectURL(new Blob([calendarFile(passes)], { type: 'text/calendar' }))
  const link = Object.assign(document.createElement('a'), { href: url, download: `${name}.ics` })
  link.click()
  URL.revokeObjectURL(url)
}
