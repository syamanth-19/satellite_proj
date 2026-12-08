import assert from 'node:assert/strict'
import { test } from 'node:test'
import { extremes, forecast, pdop, prepare, quality, shortName, visible } from '../src/navigation.js'

const sat = (elevation, azimuth, system = 'gps') => ({ system, elevation, azimuth })

test('a well spread set of satellites gives a good PDOP', () => {
  // One overhead and three low ones evenly around: the textbook best case for four.
  const value = pdop([sat(90, 0), sat(10, 0), sat(10, 120), sat(10, 240)])
  assert.ok(value > 1.3 && value < 2, String(value))
  assert.equal(quality(value), 'Excellent')
})

test('bunched satellites are poor, and too few give no fix', () => {
  const bunched = pdop([sat(60, 0), sat(62, 5), sat(58, 8), sat(61, 12)])
  assert.ok(bunched === null || bunched > 6)
  assert.equal(pdop([sat(90, 0), sat(10, 0), sat(10, 120)]), null)
  // A second system needs one more satellite for its own clock.
  assert.equal(pdop([sat(90, 0), sat(10, 0), sat(10, 120), sat(10, 240, 'navic')]), null)
  assert.equal(quality(null), 'No position fix')
})

// Geostationary, above 80 degrees east.
const record = (working, NORAD_CAT_ID) => ({
  OBJECT_NAME: 'TEST', OBJECT_ID: '2020-001A', NORAD_CAT_ID, working,
  EPOCH: '2026-12-08T00:00:00', MEAN_MOTION: 1.0027, ECCENTRICITY: 0.0001, INCLINATION: 0.05,
  RA_OF_ASC_NODE: 0, ARG_OF_PERICENTER: 0, MEAN_ANOMALY: 157, BSTAR: 0, MEAN_MOTION_DOT: 0,
  MEAN_MOTION_DDOT: 0, CLASSIFICATION_TYPE: 'U', ELEMENT_SET_NO: 1, REV_AT_EPOCH: 1, EPHEMERIS_TYPE: 0,
})

test('only working satellites above the horizon limit are counted, including six-digit numbers', () => {
  const { navic } = prepare({ navic: [record(true, 101228), record(false, 39199)] })
  const date = new Date('2026-12-08T00:00:00Z')
  const seen = [0, 90, 180, -90].flatMap((longitude) =>
    visible(navic, { latitude: 0, longitude }, date),
  )
  assert.ok(seen.length >= 1)
  assert.ok(seen.every((s) => s.record.NORAD_CAT_ID === 101228))
})

test('the day forecast finds the best and weakest moments', () => {
  const points = forecast([], { latitude: 17, longitude: 78 }, new Date(), 1, 15)
  assert.equal(points.length, 5)
  const { best, worst } = extremes([
    { time: 1, count: 8, pdop: 1.5 },
    { time: 2, count: 3, pdop: null },
    { time: 3, count: 5, pdop: 7 },
  ])
  assert.equal(best.time, 1)
  assert.equal(worst.time, 2)
})

test('globe names are short and say which system', () => {
  assert.equal(shortName('gps', 'GPS BIIR-5  (PRN 22)'), 'GPS 22')
  assert.equal(shortName('galileo', 'GSAT0201 (GALILEO 5)'), 'Galileo 5')
  assert.equal(shortName('galileo', 'GSAT0101 (GALILEO-PFM)'), 'Galileo PFM')
  assert.equal(shortName('glonass', 'COSMOS 2433 (720)'), 'GLONASS 720')
  assert.equal(shortName('glonass', 'COSMOS 2621'), 'GLONASS 2621')
  assert.equal(shortName('beidou', 'BEIDOU-3 M1 (C19)'), 'BeiDou C19')
  assert.equal(shortName('qzss', 'QZS-2 (QZSS/PRN 194)'), 'QZS-2')
  assert.equal(shortName('navic', 'NVS-01 (IRNSS-1J)'), 'NVS-01')
})
