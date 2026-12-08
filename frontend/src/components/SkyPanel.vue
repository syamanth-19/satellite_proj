<script setup>
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { fetchSatellite } from '../api.js'
import { describe, downloadCalendar } from '../calendar.js'
import { localTime } from '../format.js'
import { BRIGHT, endOfTonight, visiblePasses } from '../sky.js'
import { zoneAt, zoneName } from '../timezone.js'
import { cloudAt, fetchClouds } from '../weather.js'
import { useObserver } from '../useObserver.js'
import LocationPicker from './LocationPicker.vue'

const props = defineProps({ tracked: { type: Array, required: true } })
defineEmits(['show', 'animate'])

const { observer } = useObserver()
const timeZone = computed(() => observer.value && zoneAt(observer.value))
const result = shallowRef(null) // { tonight, later }
const message = ref('')
let run = 0 // a newer search makes the older one stop
onUnmounted(() => run++)

const trackedKey = computed(() => props.tracked.map((item) => item.record.NORAD_CAT_ID).join())

async function search() {
  const mine = ++run
  result.value = null
  message.value = ''
  const place = observer.value
  if (!place) return

  const records = new Map(props.tracked.map((item) => [item.record.NORAD_CAT_ID, item.record]))
  const missing = Object.keys(BRIGHT).map(Number).filter((id) => !records.has(id))
  const loaded = await Promise.allSettled(missing.map(fetchSatellite))
  loaded.forEach((r) => r.status === 'fulfilled' && records.set(r.value.NORAD_CAT_ID, r.value))
  if (mine !== run) return
  if (!records.size) {
    message.value = loaded[0].reason.message
    return
  }

  const now = new Date()
  const passes = []
  for (const record of records.values()) {
    await new Promise((resolve) => setTimeout(resolve)) // keeps the globe moving
    if (mine !== run) return
    passes.push(...visiblePasses(record, place, now))
  }
  passes.sort((a, b) => a.start.time - b.start.time)
  const morning = endOfTonight(place, now)
  result.value = {
    tonight: passes.filter((p) => p.start.time < morning),
    later: passes.filter((p) => p.start.time >= morning),
  }
}

watch([observer, trackedKey], search, { immediate: true })

const clouds = shallowRef(null)
const weatherProblem = ref(false)
watch(
  observer,
  async (place) => {
    clouds.value = null
    weatherProblem.value = false
    if (!place) return
    try {
      const forecast = await fetchClouds(place)
      if (place === observer.value) clouds.value = forecast
    } catch {
      if (place === observer.value) weatherProblem.value = true
    }
  },
  { immediate: true },
)
// Whether it is worth stepping outside, going by the forecast.
const ADVICE = {
  Clear: 'go and look',
  'Partly cloudy': 'you might see it',
  Cloudy: 'you probably will not see it',
}
const sky = (pass) => cloudAt(clouds.value, pass.peak.time)

const sections = computed(() =>
  result.value
    ? [
        { title: 'Tonight', passes: result.value.tonight },
        { title: 'Later this week', passes: result.value.later },
      ]
    : [],
)
const everything = computed(() => [...(result.value?.tonight ?? []), ...(result.value?.later ?? [])])
const minutes = (pass) => Math.max(1, Math.round((pass.end.time - pass.start.time) / 60_000))
</script>

<template>
  <LocationPicker />
  <p v-if="!observer" class="hint">Choose your location to see what you can spot.</p>
  <p v-else-if="message" class="message">{{ message }}</p>
  <p v-else-if="!result" class="hint">Looking at your sky…</p>
  <template v-else>
    <p class="hint">Times are in {{ zoneName(timeZone) }}, the time at the chosen place.</p>
    <template v-for="section in sections" :key="section.title">
      <h3>{{ section.title }}</h3>
      <p v-if="!section.passes.length" class="hint">Nothing to see.</p>
      <ul v-else class="results">
        <li v-for="pass in section.passes" :key="`${pass.record.NORAD_CAT_ID}-${pass.start.time}`">
          <strong><span class="num">{{ localTime(pass.start.time, timeZone) }}</span> · {{ pass.name }}</strong>
          <span>{{ describe(pass) }}</span>
          <span v-if="sky(pass)" :class="{ visible: sky(pass).label === 'Clear' }">
            {{ sky(pass).label }} (<b class="num">{{ sky(pass).percent }}%</b> cloud): {{ ADVICE[sky(pass).label] }}
          </span>
          <small>
            About <b class="num">{{ minutes(pass) }} min</b> ·
            {{ BRIGHT[pass.record.NORAD_CAT_ID]?.note ?? 'May be too faint to see' }}
          </small>
          <div class="buttons">
            <button type="button" class="action" @click="$emit('animate', { pass, observer, timeZone })">
              ▶ Animate
            </button>
            <button type="button" class="action" @click="downloadCalendar([pass], 'satellite-pass')">
              Add to calendar
            </button>
            <button type="button" class="action" @click="$emit('show', pass.record)">Show on globe</button>
          </div>
        </li>
      </ul>
    </template>
    <button
      v-if="everything.length > 1"
      type="button"
      class="action wide"
      @click="downloadCalendar(everything, 'satellite-passes')"
    >
      Add all {{ everything.length }} to calendar
    </button>
    <p v-if="weatherProblem" class="message">Cloud forecast is not available now.</p>
    <p v-else class="hint">
      Cloud forecast by <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo</a>
      (your location is sent rounded to about 10 km).
    </p>
    <p class="hint">
      Covers the ISS, Tiangong, Hubble and the objects you have selected. "10° up" is about the
      width of your fist held at arm's length. Check again on the day: the cloud forecast changes,
      and times shift when a satellite changes its orbit.
    </p>
  </template>
</template>
