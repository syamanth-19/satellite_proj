// Draws a whole catalog as small dots.
import { Cartesian3, Color, PointPrimitiveCollection } from 'cesium'
import { touchDevice } from './device.js'

/** Returns a function that removes the dots again. */
export function showAllSatellites(viewer, records, cssColor, alpha = 0.8) {
  // One batched collection is far cheaper than one Cesium entity per satellite.
  const points = viewer.scene.primitives.add(new PointPrimitiveCollection())
  const color = Color.fromCssColorString(cssColor).withAlpha(alpha)
  const dots = records.map((record) => points.add({ id: record, show: false, pixelSize: 2.5, color }))

  const worker = new Worker(new URL('./allSatellites.worker.js', import.meta.url), { type: 'module' })
  const scratch = new Cartesian3()
  worker.onmessage = ({ data: { positions } }) => {
    dots.forEach((dot, i) => {
      const x = positions[i * 3]
      dot.show = !Number.isNaN(x)
      if (dot.show) dot.position = Cartesian3.fromElements(x, positions[i * 3 + 1], positions[i * 3 + 2], scratch)
    })
  }
  // Moving thousands of dots causes a short hitch, so phones do it less often.
  worker.postMessage({ records, intervalMs: touchDevice ? 5000 : 1000 })

  return () => {
    worker.terminate()
    viewer.scene.primitives.remove(points)
  }
}
