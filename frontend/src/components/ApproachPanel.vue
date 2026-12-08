<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { fetchApproaches } from '../api.js'
import { localTime } from '../format.js'

const props = defineProps({
  satellite: { type: Object, required: true },
  shownIds: { type: Set, required: true },
})
defineEmits(['show'])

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
      {{ result.total_events }} found, closest first. Checked {{ result.candidates.toLocaleString() }}
      of {{ result.objects.toLocaleString() }} objects that share its altitude.
    </p>
    <p v-if="result.missing_debris" class="message">Some debris data could not be downloaded.</p>
    <ul class="results">
      <li v-for="event in result.events" :key="`${event.record.NORAD_CAT_ID}-${event.time}`">
        <strong>{{ event.record.OBJECT_NAME }}</strong>
        <span>{{ localTime(event.time) }}</span>
        <span>{{ event.miss_km.toFixed(2) }} km apart · {{ event.speed_km_s.toFixed(1) }} km/s</span>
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
    <p class="message">
      These are estimates from public data, which can be wrong by kilometres. This is not a
      collision warning.
    </p>
  </template>
</template>
