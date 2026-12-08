<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  readings: { type: Array, required: true }, // cloud-free ones, oldest first
  from: { type: Number, required: true },
  selected: { type: Object, default: null },
})
const emit = defineEmits(['select'])

const WIDTH = 270
const HEIGHT = 110
const LEFT = 24
const BOTTOM = 14
const GAP_MS = 25 * 86_400_000 // do not draw a line across a long cloudy gap

const end = Date.now()
const top = computed(() => Math.max(0.8, ...props.readings.map((r) => r.ndvi)))
const bottom = computed(() => Math.min(0, ...props.readings.map((r) => r.ndvi)))
const x = (time) => LEFT + ((time - props.from) / (end - props.from)) * (WIDTH - LEFT - 6)
const y = (value) =>
  6 + ((top.value - value) / (top.value - bottom.value)) * (HEIGHT - BOTTOM - 6)

const lines = computed(() => {
  const parts = []
  props.readings.forEach((reading, i) => {
    if (!i || reading.time - props.readings[i - 1].time > GAP_MS) parts.push([])
    parts.at(-1).push(`${x(reading.time)},${y(reading.ndvi)}`)
  })
  return parts.map((points) => points.join(' '))
})

const months = computed(() => {
  const marks = []
  const date = new Date(props.from)
  date.setDate(1)
  const step = end - props.from > 250 * 86_400_000 ? 2 : 1
  for (date.setMonth(date.getMonth() + 1); date.getTime() < end; date.setMonth(date.getMonth() + step)) {
    marks.push({ at: x(date.getTime()), name: date.toLocaleDateString(undefined, { month: 'short' }) })
  }
  return marks
})

const hovered = ref(null)
const shown = computed(() => hovered.value ?? props.selected)

function nearest(event) {
  const box = event.currentTarget.getBoundingClientRect()
  const at = ((event.clientX - box.left) / box.width) * WIDTH
  return props.readings.reduce((best, r) =>
    Math.abs(x(r.time) - at) < Math.abs(x(best.time) - at) ? r : best,
  )
}

const date = (time) =>
  new Date(time).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
</script>

<template>
  <figure class="chart">
    <figcaption>
      <span>Greenness (NDVI)</span>
      <span v-if="shown">{{ date(shown.time) }}: <b class="num">{{ shown.ndvi.toFixed(2) }}</b></span>
    </figcaption>
    <svg
      :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
      role="img"
      aria-label="Greenness over time. The same numbers are in the table below."
      @pointermove="hovered = nearest($event)"
      @pointerleave="hovered = null"
      @click="emit('select', nearest($event))"
    >
      <template v-for="value in [0, 0.2, 0.4, 0.6, 0.8]" :key="value">
        <line class="grid" :x1="LEFT" :x2="WIDTH" :y1="y(value)" :y2="y(value)" />
        <text :x="LEFT - 4" :y="y(value) + 3" text-anchor="end">{{ value }}</text>
      </template>
      <text v-for="month in months" :key="month.at" :x="month.at" :y="HEIGHT - 3">
        {{ month.name }}
      </text>
      <polyline v-for="points in lines" :key="points" class="line" :points="points" />
      <circle v-for="r in readings" :key="r.day" class="point" :cx="x(r.time)" :cy="y(r.ndvi)" r="2.5" />
      <template v-if="shown">
        <line class="cross" :x1="x(shown.time)" :x2="x(shown.time)" y1="6" :y2="HEIGHT - BOTTOM" />
        <circle class="dot" :cx="x(shown.time)" :cy="y(shown.ndvi)" r="5" />
      </template>
    </svg>
  </figure>
</template>
