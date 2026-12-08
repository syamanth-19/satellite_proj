// Replays one close approach: both objects move through the moment they are nearest.
import {
  ArcType,
  CallbackPositionProperty,
  CallbackProperty,
  Cartesian2,
  Cartesian3,
  ClockRange,
  ClockStep,
  Color,
  JulianDate,
} from 'cesium'
import { propagate } from 'satellite.js'
import { shallowReactive } from 'vue'
import { positionAt, toSatrec } from './orbit.js'

export const WINDOW_SECONDS = 60
const START_AT = -20
// The other object. None of the tracking colours is pure white, so it stands apart.
const OTHER_COLOR = '#ffffff'

const toCartesian = (p) => Cartesian3.fromDegrees(p.longitude, p.latitude, p.altitudeKm * 1000)

/** Distance between the two objects in km, or null. */
export function separationKm(first, second, date) {
  const a = propagate(first, date)?.position
  const b = propagate(second, date)?.position
  return a && b ? Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) : null
}

export function startReplay(viewer, { target, other, time, color }) {
  const colors = [color, OTHER_COLOR]
  const records = [target, other]
  const satrecs = records.map(toSatrec)
  const closest = JulianDate.fromDate(new Date(time))
  const shift = (seconds) => JulianDate.addSeconds(closest, seconds, new JulianDate())
  const pointAt = (satrec, julian) => {
    const point = positionAt(satrec, JulianDate.toDate(julian))
    return point ? toCartesian(point) : undefined
  }

  viewer.entities.removeAll()
  const objects = satrecs.map((satrec, i) => {
    const paint = Color.fromCssColorString(colors[i])
    const path = []
    for (let s = -WINDOW_SECONDS; s <= WINDOW_SECONDS; s += 2) {
      const point = pointAt(satrec, shift(s))
      if (point) path.push(point)
    }
    viewer.entities.add({
      polyline: { positions: path, width: 2, material: paint.withAlpha(0.7), arcType: ArcType.NONE },
    })
    return viewer.entities.add({
      position: new CallbackPositionProperty((julian) => pointAt(satrec, julian), false),
      point: { pixelSize: 12, color: paint, outlineColor: Color.BLACK, outlineWidth: 2 },
      label: {
        text: records[i].OBJECT_NAME,
        font: '14px sans-serif',
        // One label above and one below, so they stay readable when the dots overlap.
        pixelOffset: new Cartesian2(0, i === 0 ? -22 : 22),
      },
    })
  })
  // A line joining the two objects.
  viewer.entities.add({
    polyline: {
      positions: new CallbackProperty((julian) => {
        const ends = satrecs.map((satrec) => pointAt(satrec, julian))
        return ends.every(Boolean) ? ends : []
      }, false),
      width: 1,
      material: Color.WHITE.withAlpha(0.6),
      arcType: ArcType.NONE,
    },
  })

  const { clock } = viewer
  clock.startTime = shift(-WINDOW_SECONDS)
  clock.stopTime = shift(WINDOW_SECONDS)
  clock.currentTime = shift(START_AT)
  clock.clockRange = ClockRange.LOOP_STOP
  clock.clockStep = ClockStep.SYSTEM_CLOCK_MULTIPLIER
  clock.multiplier = 1
  clock.shouldAnimate = true

  // The camera follows the selected satellite.
  objects[0].viewFrom = new Cartesian3(0, -220_000, 160_000)
  viewer.trackedEntity = objects[0]

  const state = shallowReactive({ seconds: START_AT, distanceKm: null, playing: true, speed: 1 })
  const update = () => {
    state.seconds = JulianDate.secondsDifference(clock.currentTime, closest)
    state.distanceKm = separationKm(...satrecs, JulianDate.toDate(clock.currentTime))
  }
  const stopListening = clock.onTick.addEventListener(update)
  update()

  return {
    state,
    colors,
    names: records.map((record) => record.OBJECT_NAME),
    seek(seconds) {
      this.setPlaying(false)
      clock.currentTime = shift(seconds)
      update()
    },
    setPlaying(playing) {
      clock.shouldAnimate = state.playing = playing
    },
    setSpeed(speed) {
      clock.multiplier = state.speed = speed
    },
    stop() {
      stopListening()
      viewer.trackedEntity = undefined
      viewer.entities.removeAll()
      clock.clockRange = ClockRange.UNBOUNDED
      clock.currentTime = JulianDate.now()
      clock.multiplier = 1
      clock.shouldAnimate = true
    },
  }
}
