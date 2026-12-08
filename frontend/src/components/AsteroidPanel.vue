<script setup>
import { computed, ref, shallowRef } from 'vue'
import { fetchAsteroids } from '../api.js'
import { localTime } from '../format.js'

const approaches = shallowRef(null)
const message = ref('')
const filter = ref('all') // 'all' | 'moon' | 'big'

fetchAsteroids().then(
  (result) => (approaches.value = result.approaches),
  (problem) => (message.value = problem.message),
)

const FILTERS = {
  all: { label: 'All', keep: () => true },
  moon: { label: 'Near the Moon', keep: (a) => a.moon_distances <= 2 },
  big: { label: '100 m or more', keep: (a) => a.size_max_m >= 100 },
}
const shown = computed(() => approaches.value?.filter(FILTERS[filter.value].keep) ?? [])

const metres = (value) =>
  value >= 1000 ? `${(value / 1000).toFixed(1)} km` : `${Math.round(value)} m`
function size(a) {
  if (a.size_max_m == null) return 'Size unknown'
  if (a.measured) return `${metres(a.size_max_m)} across (measured)`
  return `about ${metres(a.size_min_m)} to ${metres(a.size_max_m)} across`
}
// The bar runs to 20 Moon distances; the mark at 5% is the Moon.
const along = (a) => `${Math.min(100, (a.moon_distances / 20) * 100)}%`
</script>

<template>
  <p v-if="message" class="message">{{ message }}</p>
  <p v-else-if="!approaches" class="hint">Loading…</p>
  <template v-else>
    <p class="hint">
      <b class="num">{{ approaches.length }}</b> known asteroids pass within 20 times the Moon's
      distance in the next 60 days. <strong>Passing is not hitting.</strong>
    </p>
    <div class="tabs">
      <button
        v-for="(item, key) in FILTERS"
        :key="key"
        type="button"
        :aria-pressed="filter === key"
        @click="filter = key"
      >
        {{ item.label }}
      </button>
    </div>
    <p v-if="!shown.length" class="hint">None in this group.</p>
    <ul class="results">
      <li v-for="a in shown" :key="a.id + a.time">
        <strong>
          {{ a.name }}
          <span v-if="a.moon_distances < 1" class="badge medium">Closer than the Moon</span>
        </strong>
        <span class="num">{{ localTime(a.time) }}</span>
        <span>
          <b class="num">{{ a.moon_distances.toFixed(1) }}×</b> the Moon's distance
          (<b class="num">{{ Math.round(a.distance_km).toLocaleString() }} km</b>)
        </span>
        <span class="distance-bar" aria-hidden="true">
          <i class="moon"></i><i class="rock" :style="{ left: along(a) }"></i>
        </span>
        <small>{{ size(a) }} · {{ a.speed_km_s.toFixed(1) }} km/s</small>
        <a :href="`https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=${encodeURIComponent(a.id)}`" target="_blank" rel="noopener">
          Details at NASA JPL
        </a>
      </li>
    </ul>
    <p class="hint">
      Data: NASA JPL. Bar: Earth is at the left end, the white mark is the Moon, the dot is the
      asteroid. Unmeasured sizes are estimated from brightness.
    </p>
  </template>
</template>
