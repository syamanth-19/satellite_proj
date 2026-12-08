<script setup>
// How many navigation satellites a receiver at your place can use, now and over a day.
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { clockTime } from '../format.js'
import { extremes, forecast, MASK_DEGREES, pdop, quality, SYSTEMS, visible } from '../navigation.js'
import { zoneAt, zoneName } from '../timezone.js'
import { useNavigation } from '../useNavigation.js'
import { useObserver } from '../useObserver.js'
import LocationPicker from './LocationPicker.vue'

const { chosen } = useNavigation()
const { observer } = useObserver()
const timeZone = computed(() => observer.value && zoneAt(observer.value))

const now = ref(Date.now())
const timer = setInterval(() => (now.value = Date.now()), 15_000)
onUnmounted(() => clearInterval(timer))

const seen = computed(() =>
  observer.value ? visible(chosen.value, observer.value, new Date(now.value)) : [],
)
const dilution = computed(() => pdop(seen.value))
const counts = computed(() =>
  Object.keys(SYSTEMS)
    .filter((key) => chosen.value.some((s) => s.system === key))
    .map((key) => ({ key, ...SYSTEMS[key], count: seen.value.filter((s) => s.system === key).length })),
)

// Sky plot: the middle is straight up, the edge is the horizon, east is on the left.
const dot = ({ elevation, azimuth }) => {
  const radius = ((90 - elevation) / 90) * 80
  const angle = (azimuth * Math.PI) / 180
  return { cx: 100 - radius * Math.sin(angle), cy: 100 - radius * Math.cos(angle) }
}

const day = shallowRef([])
watch(
  [chosen, observer],
  () => {
    day.value =
      observer.value && chosen.value.length
        ? forecast(chosen.value, observer.value, new Date())
        : []
  },
  { immediate: true },
)
// With NavIC alone the result is poor, which is worth explaining.
const weakNavic = computed(
  () => chosen.value.every((s) => s.system === 'navic') && (dilution.value ?? 99) > 6,
)
const range = computed(() => day.value.length && extremes(day.value))

const WIDTH = 270
const HEIGHT = 110
const LEFT = 24
const top = computed(() => Math.max(4, ...day.value.map((p) => p.count)) + 1)
const x = (i) => LEFT + (i / (day.value.length - 1)) * (WIDTH - LEFT - 6)
const y = (count) => 6 + (1 - count / top.value) * (HEIGHT - 20)
const hovered = ref(null)
function hover(event) {
  const box = event.currentTarget.getBoundingClientRect()
  const at = ((event.clientX - box.left) / box.width) * WIDTH
  const index = Math.round(((at - LEFT) / (WIDTH - LEFT - 6)) * (day.value.length - 1))
  hovered.value = Math.min(day.value.length - 1, Math.max(0, index))
}
const describe = (point) =>
  `${point.count} satellites, ${quality(point.pdop).toLowerCase()}` +
  (point.pdop === null ? '' : ` (PDOP ${point.pdop.toFixed(1)})`)
</script>

<template>
  <h3>Position planner</h3>
  <p class="hint">How good will a satellite position fix be at your place?</p>
  <LocationPicker />
  <p v-if="!observer" class="hint">Choose your location.</p>
  <p v-else-if="!chosen.length" class="hint">Switch on at least one system above.</p>
  <template v-else>
    <p>
      <strong><span class="num">{{ seen.length }}</span> usable satellites above you now</strong>
      <br />
      <span v-for="system in counts" :key="system.key" class="tally">
        {{ system.name }} <b class="num">{{ system.count }}</b>
      </span>
      <br />
      Accuracy outlook: <strong>{{ quality(dilution) }}</strong>
      <template v-if="dilution !== null">(PDOP <b class="num">{{ dilution.toFixed(1) }}</b>)</template>
    </p>

    <p v-if="weakNavic" class="message">
      NavIC alone is weak at the moment: only four satellites work, and two of them (NVS-01 and
      IRNSS-1G) sit at almost the same spot. Switch on GPS too and compare.
    </p>

    <svg class="sky-plot" viewBox="0 0 200 200" role="img" aria-label="Where the satellites are in your sky">
      <circle class="horizon" cx="100" cy="100" r="80" />
      <circle class="ring" cx="100" cy="100" :r="(80 * (90 - MASK_DEGREES)) / 90" />
      <circle class="ring" cx="100" cy="100" r="40" />
      <text x="100" y="11">N</text>
      <text x="100" y="192">S</text>
      <text x="10" y="101">E</text>
      <text x="190" y="101">W</text>
      <circle
        v-for="satellite in seen"
        :key="satellite.record.NORAD_CAT_ID"
        v-bind="dot(satellite)"
        r="5"
        :fill="SYSTEMS[satellite.system].color"
        stroke="#000"
      >
        <title>{{ satellite.record.OBJECT_NAME }}, {{ Math.round(satellite.elevation) }}° up</title>
      </circle>
    </svg>

    <figure v-if="day.length" class="chart">
      <figcaption>
        <span>Usable satellites, next 24 h</span>
        <span v-if="hovered !== null">
          {{ clockTime(day[hovered].time, timeZone) }}: <b class="num">{{ day[hovered].count }}</b>
        </span>
      </figcaption>
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        role="img"
        aria-label="Number of usable satellites over the next 24 hours"
        @pointermove="hover"
        @pointerleave="hovered = null"
      >
        <template v-for="value in [0, Math.round(top / 2), top - 1]" :key="value">
          <line class="grid" :x1="LEFT" :x2="WIDTH" :y1="y(value)" :y2="y(value)" />
          <text :x="LEFT - 4" :y="y(value) + 3" text-anchor="end">{{ value }}</text>
        </template>
        <text v-for="i in [0, 24, 48, 72]" :key="i" :x="x(i)" :y="HEIGHT - 3">
          {{ clockTime(day[i].time, timeZone) }}
        </text>
        <polyline class="line" :points="day.map((p, i) => `${x(i)},${y(p.count)}`).join(' ')" />
        <template v-if="hovered !== null">
          <line class="cross" :x1="x(hovered)" :x2="x(hovered)" y1="6" :y2="HEIGHT - 14" />
          <circle class="dot" :cx="x(hovered)" :cy="y(day[hovered].count)" r="4" />
        </template>
      </svg>
    </figure>

    <template v-if="range">
      <p>
        <strong>Best time:</strong> <span class="num">{{ clockTime(range.best.time, timeZone) }}</span>,
        {{ describe(range.best) }}<br />
        <strong>Weakest time:</strong> <span class="num">{{ clockTime(range.worst.time, timeZone) }}</span>,
        {{ describe(range.worst) }}
      </p>
    </template>
    <p class="hint">
      Times are in {{ zoneName(timeZone) }}. Counts satellites at least {{ MASK_DEGREES }}° up with
      an open sky; buildings and trees hide some. PDOP measures how well spread they are: under 2
      is excellent, over 6 is poor. Your device must support a system to use it, and many phones do
      not receive NavIC.
    </p>
  </template>
</template>
