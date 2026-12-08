import assert from 'node:assert/strict'
import { test } from 'node:test'
import { degreesLat, degreesLong, eciToGeodetic, gstime, propagate } from 'satellite.js'
import { greennessFormula, groupDays, movePlace, parsePlace, readGreenness } from '../src/fieldData.js'
import { pictureTimes } from '../src/imaging.js'
import { toSatrec } from '../src/orbit.js'
import { sunElevation } from '../src/passes.js'
import { cloudAt } from '../src/weather.js'

// A sun-synchronous orbit like Sentinel-2.
const record = {
  OBJECT_NAME: 'TEST', OBJECT_ID: '2020-001A', NORAD_CAT_ID: 99999,
  EPOCH: '2026-12-08T06:00:00', MEAN_MOTION: 14.308, ECCENTRICITY: 0.0001,
  INCLINATION: 98.57, RA_OF_ASC_NODE: 60, ARG_OF_PERICENTER: 90, MEAN_ANOMALY: 0,
  BSTAR: 0, MEAN_MOTION_DOT: 0, MEAN_MOTION_DDOT: 0, CLASSIFICATION_TYPE: 'U',
  ELEMENT_SET_NO: 1, REV_AT_EPOCH: 1, EPHEMERIS_TYPE: 0,
}
const satrec = toSatrec(record)

function below(date) {
  const point = eciToGeodetic(propagate(satrec, date).position, gstime(date))
  return { latitude: degreesLat(point.latitude), longitude: degreesLong(point.longitude) }
}

test('a place right under a daytime flight is found at that time', () => {
  const start = Date.parse('2026-12-09T00:00:00Z')
  let time = start
  let place
  do {
    time += 60_000
    place = below(new Date(time))
  } while (!(place.latitude > 15 && place.latitude < 20 && sunElevation(place, new Date(time)) > 30))

  const found = pictureTimes(satrec, 290, place, new Date(time - 3_600_000), 0.1)
  assert.equal(found.length, 1)
  assert.ok(Math.abs(found[0].time - time) < 2000, `off by ${found[0].time - time} ms`)
  assert.ok(found[0].offsetKm < 5)

  // 200 km to the side is outside a 290 km wide picture, but inside a 500 km one.
  const aside = movePlace(place, 200_000, 0)
  assert.equal(pictureTimes(satrec, 290, aside, new Date(time - 3_600_000), 0.1).length, 0)
  assert.equal(pictureTimes(satrec, 500, aside, new Date(time - 3_600_000), 0.1).length, 1)
})

test('coordinates pasted from a map are understood', () => {
  assert.deepEqual(parsePlace(' 17.3912, 78.4871 '), { latitude: 17.3912, longitude: 78.4871 })
  assert.deepEqual(parsePlace('-33.9 18.4'), { latitude: -33.9, longitude: 18.4 })
  assert.equal(parsePlace('Hyderabad'), null)
  assert.equal(parsePlace('99, 10'), null)
})

test('greenness ignores cloudy pixels and squares that run off the picture', () => {
  const statistics = (clear, mean, valid = 100) => ({
    mask: { mean: clear, valid_percent: valid },
    values: { mean },
  })
  assert.deepEqual(readGreenness(statistics(0.5, 0.2)), { clear: 0.5, ndvi: 0.4 })
  assert.deepEqual(readGreenness(statistics(0, 0)), { clear: 0, ndvi: null })
  assert.equal(readGreenness(statistics(1, 0.3, 60)), null)
})

test('the added 1000 is removed only for newer files', () => {
  assert.match(greennessFormula(5.13), /B08\+B04-2000\.0/)
  assert.match(greennessFormula(2.14), /B08\+B04-0\.0/)
})

test('overlapping tiles of one day are one entry, least cloudy first', () => {
  const feature = (id, datetime, cloud) => ({
    id,
    properties: { datetime, 'eo:cloud_cover': cloud, 's2:processing_baseline': '05.13' },
  })
  const days = groupDays([
    feature('a', '2026-12-08T05:12:19Z', 9),
    feature('b', '2026-12-08T05:12:19Z', 1),
    feature('c', '2026-12-03T05:12:01Z', 46),
  ])
  assert.deepEqual(days.map((d) => d.day), ['2026-12-08', '2026-12-03'])
  assert.deepEqual(days[0].items.map((i) => i.id), ['b', 'a'])
})

test('cloud forecast uses the nearest hour and says when it does not reach', () => {
  const forecast = { times: [0, 3_600_000, 7_200_000], cloud: [10, 50, 95] }
  assert.equal(cloudAt(forecast, 1_000).label, 'Clear')
  assert.deepEqual(cloudAt(forecast, 3_500_000), { percent: 50, label: 'Partly cloudy' })
  assert.equal(cloudAt(forecast, 7_200_000).label, 'Cloudy')
  assert.equal(cloudAt(forecast, 20_000_000), null)
  assert.equal(cloudAt(null, 0), null)
})
