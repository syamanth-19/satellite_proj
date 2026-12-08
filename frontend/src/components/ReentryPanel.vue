<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { fetchReentry } from '../api.js'
import { localTime, TYPE_LABELS } from '../format.js'

defineEmits(['show'])

const report = shallowRef(null)
const message = ref('')

onMounted(async () => {
  try {
    report.value = await fetchReentry()
  } catch (error) {
    message.value = error.message
  }
})

const isPast = (time) => new Date(time) < new Date()

function uncertainty(minutes) {
  if (!minutes) return ''
  return minutes < 120 ? ` ± ${Math.round(minutes)} min` : ` ± ${Math.round(minutes / 60)} h`
}
</script>

<template>
  <p v-if="message" class="message">{{ message }}</p>
  <p v-else-if="!report" class="hint">Loading…</p>
  <template v-else>
    <p v-if="report.missing.length" class="message">
      Could not get the {{ report.missing.join(' and ') }} from Space-Track.
    </p>
    <h3>Official predictions</h3>
    <p v-if="!report.predicted.length" class="hint">None at the moment.</p>
    <ul class="results">
      <li v-for="item in report.predicted" :key="item.norad_id">
        <strong>{{ item.name }}</strong>
        <span><b class="num">{{ localTime(item.time) }}</b>{{ uncertainty(item.window_minutes) }}</span>
        <span v-if="isPast(item.time)" class="visible">Predicted time has passed</span>
        <small>{{ TYPE_LABELS[item.type] ?? 'Object' }} · {{ item.source }}</small>
        <button v-if="item.record" type="button" class="action" @click="$emit('show', item.record)">
          Show on globe
        </button>
      </li>
    </ul>
    <h3>Very low orbits ({{ report.low_total }})</h3>
    <p class="hint">
      Lowest point under {{ report.low_limit_km }} km, with no official date. Some are spacecraft
      that use engines to stay up.
    </p>
    <ul class="results">
      <li v-for="item in report.low" :key="item.norad_id">
        <strong>{{ item.name }}</strong>
        <span><b class="num">{{ Math.round(item.perigee_km) }}</b> to <b class="num">{{ Math.round(item.apogee_km) }} km</b> up</span>
        <button type="button" class="action" @click="$emit('show', item.record)">Show on globe</button>
      </li>
    </ul>
    <p class="message">
      Re-entry times are very uncertain: an hour of error moves the landing place by about
      28,000 km along the ground track.
    </p>
  </template>
</template>
