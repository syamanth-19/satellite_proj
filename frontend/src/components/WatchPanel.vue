<script setup>
import { computed } from 'vue'
import { localTime } from '../format.js'

const props = defineProps({ watch: { type: Object, required: true } })
defineEmits(['open', 'replay'])

// useWatchlist() returns refs; unwrap them for the template.
const state = computed(() => props.watch.state.value)
const LEVELS = { high: 'High', medium: 'Medium' }
</script>

<template>
  <p v-if="watch.error.value" class="message">{{ watch.error.value }}</p>
  <p v-if="!state.items.length" class="hint">
    Nothing watched yet. Select a satellite and press "☆ Watch" to have it checked automatically.
  </p>
  <template v-else>
    <p class="hint">
      Looks {{ state.days }} days ahead for Medium and High risks within {{ state.threshold_km }} km,
      every {{ state.interval_hours }} hours while the backend is running.
    </p>
    <div class="row">
      <button type="button" class="action" :disabled="state.checking" @click="watch.checkNow()">
        {{ state.checking ? 'Checking…' : 'Check now' }}
      </button>
      <button type="button" class="action" :disabled="!watch.newCount.value" @click="watch.markSeen()">
        Mark all seen
      </button>
    </div>
    <button
      v-if="watch.permission.value === 'default'"
      type="button"
      class="action wide"
      @click="watch.askPermission()"
    >
      Notify me about new risks
    </button>
    <p v-else-if="watch.permission.value === 'granted'" class="hint">
      Notifications are on while this page is open.
    </p>
    <p v-else-if="watch.permission.value === 'denied'" class="hint">
      Notifications are blocked in your browser settings.
    </p>

    <section v-for="item in state.items" :key="item.norad_id" class="watched">
      <div class="watched-head">
        <button type="button" class="link" @click="$emit('open', item.norad_id)">{{ item.name }}</button>
        <button
          type="button"
          class="link muted"
          :aria-label="`Stop watching ${item.name}`"
          @click="watch.remove(item.norad_id)"
        >
          ×
        </button>
      </div>
      <small v-if="!item.checked_at">Waiting for the first check…</small>
      <small v-else>Checked {{ localTime(item.checked_at * 1000) }}</small>
      <p v-if="item.error" class="message">{{ item.error }}</p>
      <p v-if="item.checked_at && item.full_catalog === false" class="message">
        Checked without the full Space-Track catalog.
      </p>
      <p v-if="item.checked_at && !item.error && !item.alerts.length" class="hint">
        No Medium or High risk found.
      </p>
      <ul class="results">
        <li v-for="alert in item.alerts" :key="`${alert.record.NORAD_CAT_ID}-${alert.time}`">
          <strong>
            <span class="badge" :class="alert.level">{{ LEVELS[alert.level] }}</span>
            <span v-if="alert.new" class="badge new">New</span>
            {{ alert.record.OBJECT_NAME }}
          </strong>
          <span>{{ localTime(alert.time) }} · <b class="num">{{ alert.miss_km.toFixed(2) }} km</b></span>
          <details>
            <summary>Why?</summary>
            <ul class="reasons">
              <li v-for="reason in alert.reasons" :key="reason">{{ reason }}</li>
            </ul>
          </details>
          <button type="button" class="action" @click="$emit('replay', alert)">▶ Replay</button>
        </li>
      </ul>
    </section>
  </template>
</template>
