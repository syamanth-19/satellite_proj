<script setup>
import { ref } from 'vue'
import { useObserver } from '../useObserver.js'

const CITIES = [
  { name: 'Bengaluru', latitude: 12.97, longitude: 77.59 },
  { name: 'Chennai', latitude: 13.08, longitude: 80.27 },
  { name: 'Delhi', latitude: 28.61, longitude: 77.21 },
  { name: 'Hyderabad', latitude: 17.39, longitude: 78.49 },
  { name: 'Kolkata', latitude: 22.57, longitude: 88.36 },
  { name: 'Mumbai', latitude: 19.08, longitude: 72.88 },
]

const { latitude, longitude } = useObserver()
const message = ref('')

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
</template>
