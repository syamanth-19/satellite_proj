// Draws the chosen navigation satellites on the globe, above everything else.
import {
  BillboardCollection,
  Cartesian2,
  Cartesian3,
  Color,
  LabelCollection,
  LabelStyle,
  Material,
  PolylineCollection,
} from 'cesium'
import { degreesLat, degreesLong, eciToEcf, eciToGeodetic, gstime, propagate } from 'satellite.js'
import { touchDevice } from './device.js'
import { shortName, SYSTEMS, visible } from './navigation.js'
import { marker, ring } from './navMarkers.js'

// India and about 1,500 km around it, drawn as a circle. Approximate.
const SERVICE_CENTRE = { latitude: 22, longitude: 80 }
const SERVICE_RADIUS_KM = 3000

function positionNow(satrec, date) {
  const position = propagate(satrec, date)?.position
  if (!position) return null
  const { x, y, z } = eciToEcf(position, gstime(date))
  return new Cartesian3(x * 1000, y * 1000, z * 1000)
}

/** One revolution as a ring in space, as it lies over the Earth right now. */
function orbitRing({ satrec, record }, now) {
  const periodMs = (1440 / record.MEAN_MOTION) * 60_000
  const turn = gstime(now)
  const points = []
  for (let i = 0; i <= 90; i++) {
    const position = propagate(satrec, new Date(now.getTime() + (i / 90) * periodMs))?.position
    if (!position) continue
    const { x, y, z } = eciToEcf(position, turn)
    points.push(new Cartesian3(x * 1000, y * 1000, z * 1000))
  }
  return points
}

/** A day of the point under the satellite: NavIC's figure-8 shapes. */
function groundPath({ satrec }, now) {
  const points = []
  for (let minute = 0; minute <= 1440; minute += 10) {
    const date = new Date(now.getTime() + minute * 60_000)
    const position = propagate(satrec, date)?.position
    if (!position) continue
    const point = eciToGeodetic(position, gstime(date))
    points.push(Cartesian3.fromDegrees(degreesLong(point.longitude), degreesLat(point.latitude), 30_000))
  }
  return points
}

function circleOnGround({ latitude, longitude }, radiusKm) {
  const toRad = Math.PI / 180
  const distance = radiusKm / 6371
  const lat = latitude * toRad
  const points = []
  for (let bearing = 0; bearing <= 360; bearing += 4) {
    const b = bearing * toRad
    const endLat = Math.asin(
      Math.sin(lat) * Math.cos(distance) + Math.cos(lat) * Math.sin(distance) * Math.cos(b),
    )
    const endLon =
      longitude * toRad +
      Math.atan2(
        Math.sin(b) * Math.sin(distance) * Math.cos(lat),
        Math.cos(distance) - Math.sin(lat) * Math.sin(endLat),
      )
    points.push(Cartesian3.fromRadians(endLon, endLat, 40_000))
  }
  return points
}

const line = (css, alpha = 1) =>
  Material.fromType('Color', { color: Color.fromCssColorString(css).withAlpha(alpha) })

/**
 * satellites: the chosen ones (from `prepare`). Returns a function that removes them again.
 * orbits: draw orbit rings. labels: name the satellites. place: draw lines to the NavIC satellites you can use from there.
 */
export function showNavigation(viewer, { satellites, orbits, labels, place }) {
  const { scene } = viewer
  const now = new Date()
  const paths = scene.primitives.add(new PolylineCollection())
  const links = scene.primitives.add(new PolylineCollection())
  const rings = scene.primitives.add(new BillboardCollection())
  const icons = scene.primitives.add(new BillboardCollection())
  const names = scene.primitives.add(new LabelCollection())

  const navic = satellites.filter((s) => s.system === 'navic')
  if (navic.length) {
    paths.add({ positions: circleOnGround(SERVICE_CENTRE, SERVICE_RADIUS_KM), width: 3, material: line('#ff9933') })
    names.add({
      position: Cartesian3.fromDegrees(SERVICE_CENTRE.longitude, -4, 60_000),
      text: 'NavIC service area (approx.)',
      font: '600 13px Rajdhani, sans-serif',
      fillColor: Color.fromCssColorString('#ff9933'),
      style: LabelStyle.FILL_AND_OUTLINE,
      outlineWidth: 4,
      horizontalOrigin: 0,
    })
    for (const satellite of navic) {
      if (satellite.record.working) {
        paths.add({ positions: groundPath(satellite, now), width: 2, material: line('#2ee66b', 0.9) })
      }
    }
  }
  if (orbits) {
    for (const satellite of satellites) {
      paths.add({
        positions: orbitRing(satellite, now),
        width: satellite.system === 'navic' ? 2 : 1,
        material: line(SYSTEMS[satellite.system].color, satellite.system === 'navic' ? 0.8 : 0.3),
      })
    }
  }

  const items = satellites.map((satellite) => {
    const isNavic = satellite.system === 'navic'
    const working = satellite.record.working
    const size = isNavic ? 26 : 16
    return {
      satellite,
      icon: icons.add({ id: satellite.record, image: marker(satellite.system, working), width: size, height: size }),
      ring: isNavic && working ? rings.add({ image: ring(), width: 34, height: 34 }) : null,
      // NavIC names are larger and white; the others use their system's colour.
      label: labels
        ? names.add({
            text:
              shortName(satellite.system, satellite.record.OBJECT_NAME) +
              (working === false ? ' (not in use)' : ''),
            font: isNavic ? '700 14px Rajdhani, sans-serif' : '600 12px Rajdhani, sans-serif',
            fillColor:
              working === false
                ? Color.fromCssColorString('#a1a9b8')
                : isNavic
                  ? Color.WHITE
                  : Color.fromCssColorString(SYSTEMS[satellite.system].color),
            style: LabelStyle.FILL_AND_OUTLINE,
            outlineWidth: 4,
            pixelOffset: new Cartesian2(isNavic ? 18 : 11, 0),
            verticalOrigin: 0,
          })
        : null,
    }
  })

  function move() {
    const date = new Date()
    for (const item of items) {
      const position = positionNow(item.satellite.satrec, date)
      for (const thing of [item.icon, item.ring, item.label]) {
        if (!thing) continue
        thing.show = Boolean(position)
        if (position) thing.position = position
      }
    }
    links.removeAll()
    if (!place) return
    const here = Cartesian3.fromDegrees(place.longitude, place.latitude, 50_000)
    for (const seen of visible(navic, place, date)) {
      const there = positionNow(seen.satrec, date)
      if (there) links.add({ positions: [here, there], width: 1.5, material: line('#2ee66b', 0.75) })
    }
  }
  move()
  const timer = setInterval(move, touchDevice ? 3000 : 1000)

  // The NavIC ring grows and fades, once every 1.6 seconds.
  const pulse = () => {
    const step = (performance.now() % 1600) / 1600
    for (const item of items) {
      if (!item.ring) continue
      item.ring.scale = 0.8 + step * 0.9
      item.ring.color = Color.WHITE.withAlpha(1 - step)
    }
  }
  scene.preRender.addEventListener(pulse)

  return () => {
    clearInterval(timer)
    scene.preRender.removeEventListener(pulse)
    for (const collection of [paths, links, rings, icons, names]) scene.primitives.remove(collection)
  }
}
