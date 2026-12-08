// Runs the globe's clock over one stretch of time, for the replays.
import { ClockRange, ClockStep, JulianDate } from 'cesium'
import { shallowReactive } from 'vue'

/**
 * `from`, `to` and `at` are seconds relative to `zero` (a Date).
 * `read(seconds, date)` returns the extra values to show at each moment.
 */
export function playClock(viewer, { zero, from, to, at, speed, read }) {
  const origin = JulianDate.fromDate(zero)
  const shift = (seconds) => JulianDate.addSeconds(origin, seconds, new JulianDate())

  const { clock } = viewer
  clock.startTime = shift(from)
  clock.stopTime = shift(to)
  clock.currentTime = shift(at)
  clock.clockRange = ClockRange.LOOP_STOP
  clock.clockStep = ClockStep.SYSTEM_CLOCK_MULTIPLIER
  clock.multiplier = speed
  clock.shouldAnimate = true

  const state = shallowReactive({ seconds: at, playing: true, speed })
  const update = () => {
    state.seconds = JulianDate.secondsDifference(clock.currentTime, origin)
    Object.assign(state, read(state.seconds, JulianDate.toDate(clock.currentTime)))
  }
  const stopListening = clock.onTick.addEventListener(update)
  // The first reading adds the extra keys, so they must exist before anything watches.
  update()

  return {
    state,
    seek(seconds) {
      this.setPlaying(false)
      clock.currentTime = shift(seconds)
      update()
    },
    setPlaying(playing) {
      clock.shouldAnimate = state.playing = playing
    },
    setSpeed(value) {
      clock.multiplier = state.speed = value
    },
    /** Back to the present. */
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
