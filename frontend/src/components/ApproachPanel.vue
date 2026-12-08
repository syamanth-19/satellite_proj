<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { fetchApproaches } from '../api.js'
import { localTime } from '../format.js'

const props = defineProps({
  satellite: { type: Object, required: true },
  shownIds: { type: Set, required: true },
})
const emit = defineEmits(['show', 'replay'])

const LEVELS = { high: 'High', medium: 'Medium', low: 'Low' }

function replay(event) {
  emit('replay', { target: result.value.target, other: event.record, time: event.time })
}

const hours = ref(24)
const threshold = ref(10)
const result = ref(null)
const busy = ref(false)
const message = ref('')
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

async function run() {
  busy.value = true
  message.value = ''
  result.value = null
  try {
    result.value = await fetchApproaches(
      props.satellite.NORAD_CAT_ID, hours.value, threshold.value, controller.signal,
    )
  } catch (error) {
    if (error.name !== 'AbortError') message.value = error.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="row">
    <label>
      Next
      <select v-model.number="hours">
        <option :value="24">1 day</option>
        <option :value="72">3 days</option>
        <option :value="168">7 days</option>
      </select>
    </label>
    <label>
      Within
      <select v-model.number="threshold">
        <option :value="5">5 km</option>
        <option :value="10">10 km</option>
        <option :value="25">25 km</option>
      </select>
    </label>
  </div>
  <button type="button" class="action wide" :disabled="busy" @click="run">
    {{ busy ? 'Checking… this can take a minute' : 'Find close approaches' }}
  </button>
  <p v-if="message" class="message">{{ message }}</p>

  <template v-if="result">
    <p class="hint">
      {{ result.total_events }} found, riskiest first. Checked {{ result.candidates.toLocaleString() }}
      of {{ result.objects.toLocaleString() }} objects that share its altitude.
    </p>
    <p v-if="result.full_catalog" class="hint">
      Includes dead satellites, rocket bodies and debris (Space-Track).
    </p>
    <p v-else class="message">
      Space-Track is not available, so most dead satellites, rocket bodies and debris are missing.
    </p>
    <p v-if="result.missing_debris" class="message">Some debris data could not be downloaded.</p>
    <p v-if="result.total_events" class="counts">
      <span v-for="(label, level) in LEVELS" :key="level" class="badge" :class="level">
        {{ result.level_counts[level] }} {{ label }}
      </span>
    </p>
    <ul class="results">
      <li v-for="event in result.events" :key="`${event.record.NORAD_CAT_ID}-${event.time}`">
        <strong>
          <span class="badge" :class="event.level">{{ LEVELS[event.level] }}</span>
          {{ event.record.OBJECT_NAME }}
        </strong>
        <span>{{ localTime(event.time) }}</span>
        <span><b class="num">{{ event.miss_km.toFixed(2) }} km</b> apart · <b class="num">{{ event.speed_km_s.toFixed(1) }} km/s</b></span>
        <details>
          <summary>Why {{ LEVELS[event.level] }}?</summary>
          <ul class="reasons">
            <li v-for="reason in event.reasons" :key="reason">{{ reason }}</li>
          </ul>
        </details>
        <button type="button" class="action" @click="replay(event)">▶ Replay</button>
        <button
          type="button"
          class="action"
          :disabled="shownIds.has(event.record.NORAD_CAT_ID)"
          @click="$emit('show', event.record)"
        >
          {{ shownIds.has(event.record.NORAD_CAT_ID) ? 'On the globe' : 'Show on globe' }}
        </button>
      </li>
    </ul>
    <p v-if="result.companions.length" class="hint">
      Docked or flying together (not counted): {{ result.companions.join(', ') }}
    </p>
    <details class="hint">
      <summary>What the risk estimate assumes</summary>
      <p>Public data does not say how accurate each orbit is, so we assume it:</p>
      <ul class="reasons">
        <li v-for="line in result.assumptions" :key="line">{{ line }}</li>
      </ul>
    </details>
    <p class="message">
      These are estimates from public data, which can be wrong by kilometres. This is not a
      collision warning.
    </p>
  </template>
</template>
