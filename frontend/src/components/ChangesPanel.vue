<script setup>
import { onBeforeUnmount, ref, shallowRef } from 'vue'
import { fetchChanges } from '../api.js'
import { localTime } from '../format.js'
import AltitudeChart from './AltitudeChart.vue'

const props = defineProps({ satellite: { type: Object, required: true } })

const result = shallowRef(null)
const busy = ref(false)
const message = ref('')
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

async function run() {
  busy.value = true
  message.value = ''
  try {
    result.value = await fetchChanges(props.satellite.NORAD_CAT_ID, controller.signal)
  } catch (error) {
    if (error.name !== 'AbortError') message.value = error.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <p v-if="!result" class="hint">
    Looks through the last 180 days of orbit data for sudden changes, such as engine firings. Needs
    your Space-Track login. Each object's history is downloaded once and then kept.
  </p>
  <button v-if="!result" type="button" class="action wide" :disabled="busy" @click="run">
    {{ busy ? 'Reading history…' : 'Check orbit history' }}
  </button>
  <p v-if="message" class="message">{{ message }}</p>

  <template v-if="result">
    <p class="hint">
      {{ result.events.length }} changes found in {{ Math.round(result.days) }} days
      ({{ result.points }} orbit updates).
    </p>
    <AltitudeChart v-if="result.series.length > 1" :series="result.series" :events="result.events" />
    <ul class="results">
      <li v-for="event in result.events" :key="event.to + event.kind">
        <strong>{{ event.title }}</strong>
        <span>Between {{ localTime(event.from) }} and {{ localTime(event.to) }}</span>
        <ul class="reasons">
          <li v-for="reason in event.reasons" :key="reason">{{ reason }}</li>
        </ul>
      </li>
    </ul>
    <p class="hint">
      Height changes under about 0.2 km, slow continuous thrust and sideways turns of the orbit
      do not show up. So "no changes" does not mean no engine firing. A change does not tell us why
      it was made, for example whether it was to dodge something.
    </p>
  </template>
</template>
