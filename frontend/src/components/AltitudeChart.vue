<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  series: { type: Array, required: true }, // [{ time, altitude_km }]
  events: { type: Array, required: true }, // [{ to, kind, title }]
})

const WIDTH = 300
const HEIGHT = 140
const LEFT = 36
const TOP = 16
const BOTTOM = 18
const MARKS = { raise: '▲', lower: '▼', tilt: '◆' }

const points = computed(() => props.series.map((p) => ({ t: Date.parse(p.time), v: p.altitude_km })))
const scale = computed(() => {
  const times = points.value.map((p) => p.t)
  const values = points.value.map((p) => p.v)
  const first = times[0]
  const last = times.at(-1)
  let low = Math.min(...values)
  let high = Math.max(...values)
  // Never zoom in so far that tiny noise looks like a big change.
  if (high - low < 2) {
    low -= 1
    high += 1
  }
  return {
    low,
    high,
    first,
    last,
    x: (t) => LEFT + ((t - first) / (last - first || 1)) * (WIDTH - LEFT - 4),
    y: (v) => TOP + ((high - v) / (high - low)) * (HEIGHT - TOP - BOTTOM),
  }
})
const path = computed(() =>
  points.value.map((p, i) => `${i ? 'L' : 'M'}${scale.value.x(p.t)},${scale.value.y(p.v)}`).join(''),
)

const hover = ref(null)
function move(event) {
  const box = event.currentTarget.getBoundingClientRect()
  const x = ((event.clientX - box.left) / box.width) * WIDTH
  hover.value = points.value.reduce((best, p) =>
    Math.abs(scale.value.x(p.t) - x) < Math.abs(scale.value.x(best.t) - x) ? p : best,
  )
}

const day = (t) => new Date(t).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
</script>

<template>
  <figure class="chart">
    <figcaption>
      <span>Average altitude (km)</span>
      <span v-if="hover">{{ day(hover.t) }}: {{ hover.v.toFixed(2) }} km</span>
    </figcaption>
    <svg
      :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
      role="img"
      aria-label="Average altitude over time. Orbit changes are listed below."
      @pointermove="move"
      @pointerleave="hover = null"
    >
      <g v-for="value in [scale.low, (scale.low + scale.high) / 2, scale.high]" :key="value">
        <line class="grid" :x1="LEFT" :x2="WIDTH" :y1="scale.y(value)" :y2="scale.y(value)" />
        <text :x="LEFT - 4" :y="scale.y(value) + 3" text-anchor="end">{{ value.toFixed(0) }}</text>
      </g>
      <g v-for="event in events" :key="event.to + event.kind">
        <line
          class="event"
          :x1="scale.x(Date.parse(event.to))"
          :x2="scale.x(Date.parse(event.to))"
          :y1="TOP"
          :y2="HEIGHT - BOTTOM"
        />
        <text class="mark" :x="scale.x(Date.parse(event.to))" :y="TOP - 4" text-anchor="middle">
          {{ MARKS[event.kind] }}<title>{{ event.title }}</title>
        </text>
      </g>
      <path class="line" :d="path" />
      <template v-if="hover">
        <line class="cross" :x1="scale.x(hover.t)" :x2="scale.x(hover.t)" :y1="TOP" :y2="HEIGHT - BOTTOM" />
        <circle class="dot" :cx="scale.x(hover.t)" :cy="scale.y(hover.v)" r="3.5" />
      </template>
      <text :x="LEFT" :y="HEIGHT - 4">{{ day(scale.first) }}</text>
      <text :x="WIDTH - 2" :y="HEIGHT - 4" text-anchor="end">{{ day(scale.last) }}</text>
    </svg>
  </figure>
</template>
