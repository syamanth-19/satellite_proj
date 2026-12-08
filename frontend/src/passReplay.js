// Animates one pass over the viewer, from the moment it rises until it sets.
import {
  ArcType,
  BoundingSphere,
  CallbackPositionProperty,
  CallbackProperty,
  Cartesian2,
  Cartesian3,
  Color,
  HeadingPitchRange,
  JulianDate,
} from 'cesium'
import { playClock } from './clock.js'
import { positionAt, toSatrec } from './orbit.js'
import { horizonWindow, skyAt } from './passes.js'

const VISIBLE = Color.fromCssColorString('#fde047')
const STEP_SECONDS = 5

const toCartesian = (p) => Cartesian3.fromDegrees(p.longitude, p.latitude, p.altitudeKm * 1000)

export function startPassReplay(viewer, { pass, observer, color, timeZone }) {
  const satrec = toSatrec(pass.record)
  const { rise, set } = horizonWindow(satrec, observer, pass.start.time, pass.end.time)
  const seconds = (time) => (time - rise) / 1000
  const paint = Color.fromCssColorString(color)
  const here = Cartesian3.fromDegrees(observer.longitude, observer.latitude)
  const pointAt = (date) => {
    const point = positionAt(satrec, date)
    return point ? toCartesian(point) : undefined
  }

  // Positions along the whole pass, used by the globe and by the sky chart.
  const samples = []
  for (let time = rise; time <= set; time += STEP_SECONDS * 1000) {
    const date = new Date(time)
    samples.push({ ...skyAt(satrec, observer, date), point: pointAt(date) })
  }

  viewer.entities.removeAll()
  viewer.entities.add({
    position: here,
    point: { pixelSize: 11, color: Color.WHITE, outlineColor: Color.BLACK, outlineWidth: 2 },
    label: { text: 'You', font: '14px sans-serif', pixelOffset: new Cartesian2(0, 20) },
  })
  const line = (positions, width, material) =>
    viewer.entities.add({ polyline: { positions, width, material, arcType: ArcType.NONE } })
  line(samples.map((s) => s.point).filter(Boolean), 2, paint.withAlpha(0.5))
  const seen = samples.filter((s) => s.visible).map((s) => s.point)
  if (seen.length > 1) line(seen, 5, VISIBLE)

  viewer.entities.add({
    position: new CallbackPositionProperty((julian) => pointAt(JulianDate.toDate(julian)), false),
    point: { pixelSize: 13, color: paint, outlineColor: Color.BLACK, outlineWidth: 2 },
    label: { text: pass.name, font: '14px sans-serif', pixelOffset: new Cartesian2(0, -22) },
  })
  // Your line of sight, while the satellite is above your horizon. Yellow when you can see it.
  const sight = (wanted) =>
    new CallbackProperty((julian) => {
      const date = JulianDate.toDate(julian)
      const now = skyAt(satrec, observer, date)
      const target = pointAt(date)
      return target && now.elevation >= 0 && now.visible === wanted ? [here, target] : []
    }, false)
  line(sight(true), 2, VISIBLE)
  line(sight(false), 1, Color.WHITE.withAlpha(0.35))

  // Look down on the viewer from the south, so north is at the top like on a map.
  viewer.camera.flyToBoundingSphere(new BoundingSphere(here, 1000), {
    offset: new HeadingPitchRange(0, -1.05, 6_500_000),
  })

  const player = playClock(viewer, {
    zero: new Date(rise),
    from: 0,
    to: seconds(set),
    at: 0,
    speed: 10,
    read: (_seconds, date) => ({ time: date.getTime(), sky: skyAt(satrec, observer, date) }),
  })

  return Object.assign(player, {
    kind: 'pass',
    name: pass.name,
    color,
    timeZone,
    duration: seconds(set),
    path: samples,
    highest: seconds(pass.peak.time),
    visibleFrom: seconds(pass.start.time),
  })
}
