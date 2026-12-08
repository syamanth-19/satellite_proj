import assert from 'node:assert/strict'
import { test } from 'node:test'
import { json2satrec } from 'satellite.js'
import { calendarFile } from '../src/calendar.js'
import { clockTime } from '../src/format.js'
import { horizonWindow, skyAt, sunElevation } from '../src/passes.js'
import { endOfTonight, visiblePasses } from '../src/sky.js'
import { zoneAt, zoneName } from '../src/timezone.js'

const record = {
  OBJECT_NAME: 'TEST, ONE', OBJECT_ID: '2020-001A', EPOCH: '2026-12-08T00:00:00.000000',
  MEAN_MOTION: 15.5, ECCENTRICITY: 0.0007, INCLINATION: 51.6, RA_OF_ASC_NODE: 158.7,
  ARG_OF_PERICENTER: 100, MEAN_ANOMALY: 260, EPHEMERIS_TYPE: 0, CLASSIFICATION_TYPE: 'U',
  NORAD_CAT_ID: 1, ELEMENT_SET_NO: 999, REV_AT_EPOCH: 1, BSTAR: 0.00016,
  MEAN_MOTION_DOT: 0.00008, MEAN_MOTION_DDOT: 0,
}
const home = { latitude: 17.39, longitude: 78.49 } // UTC+5:30

test('tonight ends the next morning, whether asked by day or by night', () => {
  for (const asked of ['2026-12-08T06:30:00Z', '2026-12-08T18:30:00Z']) {
    const end = endOfTonight(home, new Date(asked))
    assert.equal(new Date(end).toISOString().slice(0, 10), '2026-12-09')
    assert.ok(new Date(end).getUTCHours() < 2) // dawn is around 06:00 local
    assert.ok(sunElevation(home, new Date(end)) > -6)
  }
})

test('visible passes say when and where to look', () => {
  const passes = visiblePasses(record, home, new Date('2026-12-08T00:00:00Z'), 20)
  assert.ok(passes.length > 0)
  for (const { start, peak, end } of passes) {
    assert.ok(start.time <= peak.time && peak.time <= end.time)
    assert.ok(peak.elevation >= start.elevation && peak.elevation >= end.elevation)
    assert.match(start.direction, /north|south|east|west/)
    assert.ok(sunElevation(home, new Date(start.time)) <= -6)
  }
})

test('the calendar file has one event with a reminder, in short lines', () => {
  const [pass] = visiblePasses(record, home, new Date('2026-12-08T00:00:00Z'), 20)
  const file = calendarFile([pass])
  assert.equal(file.match(/BEGIN:VEVENT/g).length, 1)
  assert.match(file, /TRIGGER:-PT10M/)
  assert.match(file, /SUMMARY:Look up: TEST\\, ONE\r\n/)
  assert.match(file, /DTSTART:\d{8}T\d{6}Z\r\n/)
  for (const line of file.split('\r\n')) assert.ok(Buffer.byteLength(line) <= 75, line)
})

test('the replay runs from rising to setting, and says when it can be seen', () => {
  const satrec = json2satrec(record)
  const [pass] = visiblePasses(record, home, new Date('2026-12-08T00:00:00Z'), 20)
  const { rise, set } = horizonWindow(satrec, home, pass.start.time, pass.end.time)

  assert.ok(rise < pass.start.time && set > pass.end.time)
  assert.ok(skyAt(satrec, home, new Date(rise)).elevation <= 0)
  assert.ok(skyAt(satrec, home, new Date(set)).elevation <= 0)
  assert.equal(skyAt(satrec, home, new Date(pass.peak.time)).status, 'You can see it now')
})

test('times follow the chosen place, not the computer', () => {
  assert.equal(zoneAt(home), 'Asia/Kolkata')
  assert.equal(zoneName('Asia/Kolkata'), 'India Standard Time')
  const moment = '2026-12-09T00:05:00Z'
  assert.match(clockTime(moment, zoneAt(home)), /0?5:35/)
  assert.match(clockTime(moment, zoneAt({ latitude: 51.5, longitude: -0.12 })), /0?0:05|12:05/)
})
