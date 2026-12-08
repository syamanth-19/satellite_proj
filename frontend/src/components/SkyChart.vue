<script setup>
// The sky seen from below: the middle is straight up, the edge is the horizon.
import { computed } from 'vue'

const props = defineProps({
  path: { type: Array, required: true }, // [{ elevation, azimuth, visible }]
  now: { type: Object, required: true },
})

const RADIUS = 60

// Looking up, east is on the left (the opposite of a map).
function spot({ elevation, azimuth }) {
  const distance = (RADIUS * (90 - Math.max(elevation, 0))) / 90
  const angle = (azimuth * Math.PI) / 180
  return [-distance * Math.sin(angle), -distance * Math.cos(angle)]
}
const points = (list) => list.map((item) => spot(item).join()).join(' ')

const whole = computed(() => points(props.path))
const seen = computed(() => points(props.path.filter((item) => item.visible)))
const here = computed(() => spot(props.now))
</script>

<template>
  <svg class="sky-chart" viewBox="-75 -75 150 150" role="img" aria-label="Path across your sky">
    <circle class="horizon" :r="RADIUS" />
    <circle class="ring" :r="RADIUS / 2" />
    <text y="-66">N</text>
    <text y="67">S</text>
    <text x="-68">E</text>
    <text x="68">W</text>
    <polyline class="whole" :points="whole" />
    <polyline class="seen" :points="seen" />
    <circle v-if="now.elevation >= 0" class="here" :cx="here[0]" :cy="here[1]" r="4.5" />
  </svg>
</template>
