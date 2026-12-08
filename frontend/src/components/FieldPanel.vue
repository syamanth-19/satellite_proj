<script setup>
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { fetchSatellite } from '../api.js'
import { listDays, meaning, measure, movePlace, parsePlace, pictureUrl } from '../fieldData.js'
import { localTime } from '../format.js'
import { comingPictures, IMAGERS } from '../imaging.js'
import { load, save } from '../storage.js'
import { zoneAt, zoneName } from '../timezone.js'
import { cloudAt, fetchClouds } from '../weather.js'
import GreennessChart from './GreennessChart.vue'

const DAY_MS = 86_400_000
const SIZES = [
  { value: 100, label: '100 m square' },
  { value: 300, label: '300 m square' },
  { value: 1000, label: '1 km square' },
]

const place = shallowRef(load('field-location', null))
const size = ref(load('field-size', 300))
const months = ref(6)
const text = ref('')
const message = ref('')
const written = (p) => (p ? `${p.latitude}, ${p.longitude}` : '')
text.value = written(place.value)

watch(place, (value) => {
  save('field-location', value)
  text.value = written(value)
})
watch(size, (value) => save('field-size', value))

function choose() {
  const found = parsePlace(text.value)
  message.value = found ? '' : 'Write it as two numbers, like 17.3912, 78.4871'
  if (found) place.value = found
}

function useMyLocation() {
  message.value = 'Finding you…'
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      message.value = ''
      place.value = { latitude: +coords.latitude.toFixed(5), longitude: +coords.longitude.toFixed(5) }
    },
    () => (message.value = 'Location is not available here. Paste the numbers from a map.'),
  )
}

// ---- Past pictures ----
const readings = shallowRef([]) // newest first, cloudy days included
const progress = ref(null) // { done, total }
const problem = ref('')
const selected = shallowRef(null)
const from = ref(Date.now())
let history = new AbortController()

async function loadHistory() {
  history.abort()
  history = new AbortController()
  const { signal } = history
  readings.value = []
  selected.value = null
  problem.value = ''
  progress.value = null
  const spot = place.value
  if (!spot) return
  from.value = Date.now() - months.value * 30.5 * DAY_MS
  progress.value = { done: 0, total: 0 }
  try {
    const days = await listDays(spot, size.value, new Date(from.value), signal)
    progress.value = { done: 0, total: days.length }
    let failed = 0
    // Four at a time, newest first, showing results as they arrive.
    for (let i = 0; i < days.length; i += 4) {
      const batch = days.slice(i, i + 4)
      const results = await Promise.allSettled(
        batch.map((day) => measure(day, spot, size.value, signal)),
      )
      if (signal.aborted) return
      failed += results.filter((r) => r.status === 'rejected').length
      const found = results.map((r) => r.value).filter(Boolean)
      readings.value = [...readings.value, ...found]
      progress.value = { done: i + batch.length, total: days.length }
    }
    if (failed) problem.value = `${failed} of ${days.length} dates could not be read.`
    if (!days.length) problem.value = 'No pictures found for this place.'
  } catch (error) {
    if (signal.aborted) return
    problem.value = error.message
  }
  progress.value = null
}

watch([place, size, months], loadHistory, { immediate: true })

const clear = computed(() => readings.value.filter((r) => r.clear >= 0.9 && r.ndvi !== null))
const latest = computed(() => clear.value[0])
const shown = computed(() => selected.value ?? latest.value)
const before = computed(() => clear.value.find((r) => r.time <= latest.value.time - 25 * DAY_MS))
const trend = computed(() => {
  if (!before.value) return ''
  const change = latest.value.ndvi - before.value.ndvi
  if (Math.abs(change) < 0.05) return 'about the same as'
  return change > 0 ? 'greener than' : 'less green than'
})

// The picture shows more than the measured square, so you can recognise the surroundings.
const view = computed(() => Math.max(900, size.value * 3))
const outline = computed(() => `${(size.value / view.value) * 100}%`)

function recentre(event) {
  const box = event.currentTarget.getBoundingClientRect()
  const east = ((event.clientX - box.left) / box.width - 0.5) * view.value
  const north = (0.5 - (event.clientY - box.top) / box.height) * view.value
  place.value = movePlace(place.value, east, north)
}

// ---- Coming pictures ----
const coming = shallowRef(null)
const clouds = shallowRef(null)
const weatherProblem = ref('')
let run = 0

async function loadComing() {
  const mine = ++run
  coming.value = null
  clouds.value = null
  weatherProblem.value = ''
  const spot = place.value
  if (!spot) return
  fetchClouds(spot).then(
    (forecast) => mine === run && (clouds.value = forecast),
    () => mine === run && (weatherProblem.value = 'Cloud forecast is not available now.'),
  )
  const loaded = await Promise.allSettled(Object.keys(IMAGERS).map((id) => fetchSatellite(Number(id))))
  const records = loaded.filter((r) => r.status === 'fulfilled').map((r) => r.value)
  const found = []
  const now = new Date()
  for (const record of records) {
    await new Promise((resolve) => setTimeout(resolve)) // keeps the globe moving
    if (mine !== run) return
    found.push(...comingPictures([record], spot, now))
  }
  coming.value = found.sort((a, b) => a.time - b.time)
}

watch(place, loadComing, { immediate: true })
onUnmounted(() => {
  history.abort()
  run++
})

const timeZone = computed(() => place.value && zoneAt(place.value))
const day = (time) =>
  new Date(time).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
</script>

<template>
  <form class="row" @submit.prevent="choose">
    <input v-model="text" aria-label="Latitude, longitude" placeholder="17.3912, 78.4871" />
    <button type="submit" class="action narrow">Show</button>
  </form>
  <div class="row">
    <select v-model.number="size" aria-label="Size of the area to measure">
      <option v-for="option in SIZES" :key="option.value" :value="option.value">
        {{ option.label }}
      </option>
    </select>
    <button type="button" class="action" @click="useMyLocation">My location</button>
  </div>
  <p v-if="message" class="message">{{ message }}</p>

  <p v-if="!place" class="hint">
    See real satellite pictures of a field, lake or building site. In Google Maps, press and hold
    (or right-click) on the spot, copy the two numbers and paste them above.
  </p>

  <template v-else>
    <p v-if="progress" class="hint">
      Reading pictures… {{ progress.total ? `${progress.done} of ${progress.total}` : '' }}
    </p>
    <p v-if="problem" class="message">{{ problem }}</p>

    <template v-if="shown">
      <div class="field-picture" title="Click to move the square there" @click="recentre">
        <img :src="pictureUrl(shown.item, place, view)" :alt="`Satellite picture from ${day(shown.time)}`" />
        <span :style="{ width: outline, height: outline }"></span>
      </div>
      <p class="hint">
        Taken {{ day(shown.time) }}. North is up, {{ view >= 1000 ? `${view / 1000} km` : `${view} m` }}
        across. Click the picture to move the square.
      </p>
      <p>
        <strong>{{ meaning(shown.ndvi) }}</strong> (greenness <b class="num">{{ shown.ndvi.toFixed(2) }}</b>)
        <template v-if="shown === latest && before">
          <br />
          <small>{{ trend }} {{ day(before.time) }} (<b class="num">{{ before.ndvi.toFixed(2) }}</b>)</small>
        </template>
      </p>
    </template>
    <p v-else-if="!progress && !problem" class="hint">
      No cloud-free picture of this square in the last {{ months }} months.
    </p>

    <div class="tabs">
      <button type="button" :aria-pressed="months === 6" @click="months = 6">6 months</button>
      <button type="button" :aria-pressed="months === 12" @click="months = 12">1 year</button>
    </div>
    <template v-if="clear.length > 1">
      <GreennessChart
        :readings="[...clear].reverse()"
        :from="from"
        :selected="shown"
        @select="selected = $event"
      />
      <p class="hint">Click the chart to see the picture from that date. Gaps are cloudy weeks.</p>
      <details>
        <summary>{{ clear.length }} cloud-free dates as a table</summary>
        <ul class="results">
          <li v-for="reading in clear" :key="reading.day">
            <button type="button" @click="selected = reading">
              <span>{{ day(reading.time) }}</span>
              <span class="num">{{ reading.ndvi.toFixed(2) }}</span>
            </button>
          </li>
        </ul>
      </details>
    </template>

    <h3>Next pictures of this place</h3>
    <p class="hint">Times are in {{ zoneName(timeZone) }}.</p>
    <p v-if="!coming" class="hint">Working out the flights…</p>
    <p v-else-if="!coming.length" class="hint">None found in the next 16 days.</p>
    <ul v-else class="results">
      <li v-for="picture in coming" :key="`${picture.id}-${picture.time}`">
        <strong><span class="num">{{ localTime(picture.time, timeZone) }}</span> · {{ picture.name }}</strong>
        <span v-if="cloudAt(clouds, picture.time)">
          {{ cloudAt(clouds, picture.time).label }} (<b class="num">{{ cloudAt(clouds, picture.time).percent }}%</b> cloud)
          <small v-if="picture.time - Date.now() > 7 * DAY_MS">rough forecast</small>
        </span>
        <small>
          {{ picture.detail }} detail, {{ picture.source }}
          <template v-if="picture.edge"> · at the edge of the picture, may miss you</template>
          <template v-if="picture.sometimes"> · this one skips some flights, may not take one</template>
        </small>
      </li>
    </ul>
    <p v-if="weatherProblem" class="message">{{ weatherProblem }}</p>

    <p class="hint">
      Greenness is a guide, not a diagnosis: compare a field with itself over time. Pictures usually
      appear a few hours to a day after the flight. Your spot is sent to Microsoft's Planetary
      Computer to cut out the picture, and rounded to about 10 km for the weather.
    </p>
    <p class="hint">
      Contains modified Copernicus Sentinel data. Weather by
      <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo</a>.
    </p>
  </template>
</template>
