<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { TYPE_LABELS } from '../format.js'
import { periodMinutes, positionAt, toSatrec } from '../orbit.js'

const props = defineProps({ satellite: { type: Object, required: true } })

const now = ref(new Date())
const timer = setInterval(() => (now.value = new Date()), 1000)
onBeforeUnmount(() => clearInterval(timer))

const satrec = computed(() => toSatrec(props.satellite))
const position = computed(() => positionAt(satrec.value, now.value))

// CelesTrak times are UTC but have no "Z" suffix.
const dataAgeHours = computed(() => (now.value - new Date(`${props.satellite.EPOCH}Z`)) / 3_600_000)
</script>

<template>
  <dl v-if="position">
    <dt>NORAD number</dt>
    <dd>{{ satellite.NORAD_CAT_ID }}</dd>
    <template v-if="satellite.OBJECT_TYPE">
      <dt>Type</dt>
      <dd>{{ TYPE_LABELS[satellite.OBJECT_TYPE] ?? satellite.OBJECT_TYPE }}</dd>
    </template>
    <dt>Latitude</dt>
    <dd>{{ position.latitude.toFixed(3) }}°</dd>
    <dt>Longitude</dt>
    <dd>{{ position.longitude.toFixed(3) }}°</dd>
    <dt>Altitude</dt>
    <dd>{{ position.altitudeKm.toFixed(1) }} km</dd>
    <dt>Speed</dt>
    <dd>{{ position.speedKmS.toFixed(2) }} km/s</dd>
    <dt>Orbit period</dt>
    <dd>{{ periodMinutes(satellite).toFixed(1) }} min</dd>
    <dt>Inclination</dt>
    <dd>{{ satellite.INCLINATION.toFixed(2) }}°</dd>
    <dt>Orbit data age</dt>
    <dd>{{ dataAgeHours.toFixed(1) }} hours</dd>
  </dl>
  <p v-else class="message">No position can be computed for this satellite.</p>
</template>
