// Computes the position of every satellite off the main thread, so the page stays smooth.
import { eciToEcf, gstime, json2satrec, propagate } from 'satellite.js'

const INTERVAL_MS = 1000

self.onmessage = ({ data: records }) => {
  const satrecs = records.map((record) => json2satrec(record))

  const update = () => {
    const started = performance.now()
    const date = new Date()
    const gmst = gstime(date)
    // Earth-fixed x, y, z in metres for each satellite. NaN means "cannot compute".
    const positions = new Float64Array(satrecs.length * 3).fill(NaN)
    satrecs.forEach((satrec, i) => {
      const state = propagate(satrec, date)
      if (!state?.position) return
      const { x, y, z } = eciToEcf(state.position, gmst)
      positions.set([x * 1000, y * 1000, z * 1000], i * 3)
    })
    const computeMs = performance.now() - started
    self.postMessage({ positions, computeMs }, [positions.buffer])
    setTimeout(update, Math.max(INTERVAL_MS - computeMs, 100))
  }
  update()
}
