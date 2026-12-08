<script setup>
import { computed, ref, watch } from 'vue'
import { clockTime, localTime } from '../format.js'
import { toSatrec } from '../orbit.js'
import { predictPasses } from '../passes.js'

const props = defineProps({ satellite: { type: Object, required: true } })

const CITIES = [
  { name: 'Bengaluru', latitude: 12.97, longitude: 77.59 },
  { name: 'Chennai', latitude: 13.08, longitude: 80.27 },
  { name: 'Delhi', latitude: 28.61, longitude: 77.21 },
  { name: 'Hyderabad', latitude: 17.39, longitude: 78.49 },
  { name: 'Kolkata', latitude: 22.57, longitude: 88.36 },
  { name: 'Mumbai', latitude: 19.08, longitude: 72.88 },
]
const STORAGE_KEY = 'observer-location'

function savedLocation() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY))
  } catch {
    return null
  }
}

const saved = savedLocation()
const latitude = ref(saved?.latitude ?? '')
const longitude = ref(saved?.longitude ?? '')
const message = ref('')

const observer = computed(() => {
  const lat = latitude.value
  const lon = longitude.value
  const valid = typeof lat === 'number' && typeof lon === 'number'
  return valid && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { latitude: lat, longitude: lon } : null
})

watch(observer, (value) => {
  if (value) localStorage.setItem(STORAGE_KEY, JSON.stringify(value))
})

const result = computed(() =>
  observer.value ? predictPasses(toSatrec(props.satellite), observer.value, new Date()) : null,
)

function use(place) {
  latitude.value = place.latitude
  longitude.value = place.longitude
  message.value = ''
}

function useMyLocation() {
  message.value = 'Finding you…'
  navigator.geolocation.getCurrentPosition(
    ({ coords }) =>
      use({ latitude: +coords.latitude.toFixed(2), longitude: +coords.longitude.toFixed(2) }),
    () => (message.value = 'Location is not available. Pick a city or type the numbers.'),
  )
}

const onlyVisible = ref(false)
const shown = computed(() => result.value?.passes.filter((p) => !onlyVisible.value || p.visible))

const minutes = (pass) => Math.max(1, Math.round((pass.end - pass.start) / 60_000))
</script>

<template>
  <div class="row">
    <select aria-label="Choose a city" @change="use(CITIES[$event.target.value])">
      <option value="" disabled selected>City…</option>
      <option v-for="(city, i) in CITIES" :key="city.name" :value="i">{{ city.name }}</option>
    </select>
    <button type="button" class="action" @click="useMyLocation">My location</button>
  </div>
  <div class="row">
    <label>Lat <input v-model.number="latitude" type="number" min="-90" max="90" step="0.01" /></label>
    <label>Lon <input v-model.number="longitude" type="number" min="-180" max="180" step="0.01" /></label>
  </div>
  <p v-if="message" class="message">{{ message }}</p>

  <p v-if="!result" class="hint">Choose your location to see upcoming passes.</p>
  <p v-else-if="result.alwaysUp" class="hint">Always above your horizon for the next 3 days.</p>
  <p v-else-if="!result.passes.length" class="hint">No pass above 10° in the next 3 days.</p>
  <template v-else>
    <p class="hint">Next 3 days, your local time. Higher is easier to receive or see.</p>
    <label><input v-model="onlyVisible" type="checkbox" class="check" /> Only passes visible to the eye</label>
    <p v-if="!shown.length" class="hint">None in the next 3 days.</p>
    <ul class="results">
      <li v-for="pass in shown" :key="pass.start">
        <strong>{{ localTime(pass.start) }}</strong>
        <span>{{ minutes(pass) }} min · up to {{ Math.round(pass.maxElevation) }}° · {{ pass.from }} → {{ pass.to }}</span>
        <span v-if="pass.visible" class="visible">
          👁 Visible {{ clockTime(pass.visible.start) }}–{{ clockTime(pass.visible.end) }},
          up to {{ Math.round(pass.visible.maxElevation) }}°
        </span>
        <small v-else-if="pass.hidden === 'daylight'">Not visible: the sky is too bright</small>
        <small v-else>Not visible: the satellite is in Earth's shadow</small>
      </li>
    </ul>
    <p class="hint">
      "Visible" means the sky is dark and the satellite is sunlit. It does not check brightness or
      clouds. The ISS is easy to see; most small satellites are too faint.
    </p>
  </template>
</template>
