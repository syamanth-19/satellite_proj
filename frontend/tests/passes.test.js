import assert from 'node:assert/strict'
import { test } from 'node:test'
import { json2satrec } from 'satellite.js'
import { lookAt, predictPasses, sunElevation } from '../src/passes.js'

const orbit = (changes) =>
  json2satrec({
    OBJECT_NAME: 'TEST', OBJECT_ID: '2020-001A', EPOCH: '2026-12-08T00:00:00.000000',
    MEAN_MOTION: 15.5, ECCENTRICITY: 0.0007, INCLINATION: 51.6, RA_OF_ASC_NODE: 158.7,
    ARG_OF_PERICENTER: 100, MEAN_ANOMALY: 260, EPHEMERIS_TYPE: 0, CLASSIFICATION_TYPE: 'U',
    NORAD_CAT_ID: 1, ELEMENT_SET_NO: 999, REV_AT_EPOCH: 1, BSTAR: 0.00016,
    MEAN_MOTION_DOT: 0.00008, MEAN_MOTION_DDOT: 0, ...changes,
  })
const home = { latitude: 17.39, longitude: 78.49 }
const start = new Date('2026-12-08T00:00:00Z')

test('passes agree with a second-by-second scan', () => {
  const satrec = orbit()
  const { passes } = predictPasses(satrec, home, start, { days: 1 })

  const scanned = []
  let up = false
  for (let t = start.getTime(); t <= start.getTime() + 86_400_000; t += 1000) {
    const now = lookAt(satrec, home, new Date(t)).elevation >= 10
    if (now && !up) scanned.push(t)
    up = now
  }

  assert.ok(scanned.length > 0)
  // A pass shorter than the 20 s search step may be skipped.
  assert.ok(passes.length >= scanned.length - 1 && passes.length <= scanned.length)
  for (const pass of passes) {
    assert.ok(scanned.some((t) => Math.abs(t - pass.start) <= 2000))
    assert.ok(pass.end > pass.start && pass.maxElevation >= 10)
  }
})

test('a geostationary satellite overhead never sets', () => {
  const satrec = orbit({ MEAN_MOTION: 1.0027, ECCENTRICITY: 0.0001, INCLINATION: 0.01, BSTAR: 0, MEAN_MOTION_DOT: 0 })
  const below = [0, 90, 180, 270].map((longitude) =>
    predictPasses(satrec, { latitude: 0, longitude }, start, { days: 1 }),
  )
  assert.ok(below.some((r) => r.alwaysUp))
  assert.ok(below.some((r) => !r.alwaysUp && r.passes.length === 0))
})

test('passes are only visible in a dark sky', () => {
  const { passes } = predictPasses(orbit(), home, start, { days: 20 })
  const visible = passes.filter((p) => p.visible)

  assert.ok(visible.length > 0)
  assert.ok(passes.some((p) => p.hidden === 'daylight'))
  for (const { visible: window } of visible) {
    // Hyderabad is UTC+5:30, so a visible pass cannot fall between 07:00 and 17:00 there.
    const localHour = ((window.start / 3_600_000 + 5.5) % 24 + 24) % 24
    assert.ok(localHour < 7 || localHour > 17, `visible at ${localHour}`)
    assert.ok(sunElevation(home, new Date(window.start)) <= -6)
  }
})

test('the Sun is high at local noon and below the horizon at midnight', () => {
  assert.ok(sunElevation(home, new Date('2026-12-08T06:30:00Z')) > 40)
  assert.ok(sunElevation(home, new Date('2026-12-08T18:30:00Z')) < -40)
})
