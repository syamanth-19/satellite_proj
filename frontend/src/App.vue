<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import { fetchSatellite } from './api.js'
import AsteroidPanel from './components/AsteroidPanel.vue'
import FieldPanel from './components/FieldPanel.vue'
import GlobeView from './components/GlobeView.vue'
import NavigationPanel from './components/NavigationPanel.vue'
import ReentryPanel from './components/ReentryPanel.vue'
import SatellitePanel from './components/SatellitePanel.vue'
import SearchBox from './components/SearchBox.vue'
import SkyPanel from './components/SkyPanel.vue'
import TrackedList from './components/TrackedList.vue'
import WatchPanel from './components/WatchPanel.vue'
import { LAYERS } from './layers.js'
import { load, save } from './storage.js'
import { useLayers } from './useLayers.js'
import { useWatchlist } from './useWatchlist.js'

const ISS_NUMBER = 25544
// One colour per satellite, which also limits how many can be shown at once.
const COLORS = [
  '#22d3ee', '#facc15', '#f472b6', '#4ade80', '#fb923c',
  '#a78bfa', '#f87171', '#60a5fa', '#e2e8f0', '#a3e635',
]

const tracked = shallowRef([]) // [{ record, color }]
const focusedId = ref(null)
const error = ref('')
const shownIds = computed(() => new Set(tracked.value.map((item) => item.record.NORAD_CAT_ID)))
const focused = computed(() =>
  tracked.value.find((item) => item.record.NORAD_CAT_ID === focusedId.value),
)

const encounter = shallowRef(null) // the close approach or sky pass being replayed
watch(focusedId, () => (encounter.value = null))

const layers = useLayers()
const watchlist = useWatchlist()
const newAlerts = computed(() => watchlist.newCount.value)
const dock = ref(null) // 'sky' | 'nav' | 'field' | 'asteroids' | 'watch' | 'reentry' | null
const toggleDock = (name) => (dock.value = dock.value === name ? null : name)

// Phones have no room for both sides, so one opens at a time as a sheet over the globe.
const sheet = ref(null) // 'left' | 'right' | null
function toggleSheet(name) {
  sheet.value = sheet.value === name ? null : name
  if (sheet.value === 'right') dock.value ??= 'sky'
}
// Either side can be opened over the whole screen.
const full = ref(null) // 'left' | 'right' | null
function toggleFull(name) {
  full.value = full.value === name ? null : name
  if (full.value === 'right') dock.value ??= 'sky'
}
const closeOnEscape = (event) => event.key === 'Escape' && (full.value = null)
window.addEventListener('keydown', closeOnEscape)
onUnmounted(() => window.removeEventListener('keydown', closeOnEscape))
watch(sheet, () => (full.value = null))

// Get the panels out of the way to watch a replay.
watch(encounter, (value) => value && (sheet.value = full.value = null))

function showOnGlobe(record) {
  if (add(record)) sheet.value = full.value = null
}

/** Returns false if the list is full. */
function add(record, { focus = true } = {}) {
  error.value = ''
  const id = record.NORAD_CAT_ID
  if (!shownIds.value.has(id)) {
    const color = COLORS.find((c) => tracked.value.every((item) => item.color !== c))
    if (!color) {
      error.value = `You can show ${COLORS.length} objects at once. Remove one first.`
      return false
    }
    tracked.value = [...tracked.value, { record, color }]
  }
  if (focus) focusedId.value = id
  return true
}

function remove(id) {
  error.value = ''
  tracked.value = tracked.value.filter((item) => item.record.NORAD_CAT_ID !== id)
  if (focusedId.value === id) {
    focusedId.value = tracked.value.at(-1)?.record.NORAD_CAT_ID ?? null
  }
}

async function openById(id) {
  try {
    add(await fetchSatellite(id))
    // Its details are on the left side.
    if (sheet.value) sheet.value = 'left'
    else if (full.value) full.value = 'left'
  } catch (problem) {
    error.value = problem.message
  }
}

function animatePass({ pass, observer, timeZone }) {
  const item = tracked.value.find((t) => t.record.NORAD_CAT_ID === pass.record.NORAD_CAT_ID)
  encounter.value = { pass, observer, timeZone, color: item?.color ?? COLORS[0] }
}

async function replayAlert(alert) {
  if (!add(alert.target)) return
  await nextTick() // changing the focus first ends any earlier replay
  encounter.value = {
    target: alert.target, other: alert.record, time: alert.time, color: focused.value.color,
  }
}

// Bring back the objects from last time. The first visit shows the space station.
onMounted(async () => {
  const ids = load('tracked', [ISS_NUMBER])
  const results = await Promise.allSettled(ids.map(fetchSatellite))
  const restored = results.filter((r) => r.status === 'fulfilled').map((r) => r.value)
  if (ids.length && !restored.length) error.value = results[0].reason.message
  const chosen = focusedId.value // anything picked while we were loading stays selected
  restored.forEach((record) => add(record, { focus: false }))
  focusedId.value = chosen ?? restored[0]?.NORAD_CAT_ID ?? null
  // Only start saving now, so a failed start does not wipe the saved list.
  if (restored.length || !ids.length) {
    watch(tracked, (list) => save('tracked', list.map((item) => item.record.NORAD_CAT_ID)))
    save('tracked', tracked.value.map((item) => item.record.NORAD_CAT_ID))
  }
})
</script>

<template>
  <GlobeView
    :tracked="tracked"
    :focused-id="focusedId"
    :satellites-dots="layers.on.satellites ? layers.records.satellites : null"
    :debris-dots="layers.on.debris ? layers.records.debris : null"
    :encounter="encounter"
    @pick="add"
    @exit-replay="encounter = null"
  />

  <aside class="left" :class="{ open: sheet === 'left', full: full === 'left' }">
    <button type="button" class="expand" :aria-pressed="full === 'left'" @click="toggleFull('left')">
      {{ full === 'left' ? '✕ Close left panel full screen' : '⛶ Full screen left panel' }}
    </button>
    <SearchBox @select="add" />
    <p v-if="error" class="panel message">{{ error }}</p>
    <TrackedList
      v-if="tracked.length"
      :tracked="tracked"
      :focused-id="focusedId"
      @focus="focusedId = $event"
      @remove="remove"
    />
    <div v-if="focused" class="main">
      <SatellitePanel
        :key="focusedId"
        :satellite="focused.record"
        :shown-ids="shownIds"
        :watched="watchlist.watchedIds.value.has(focusedId)"
        @toggle-watch="watchlist.toggle(focusedId)"
        @show="add($event, { focus: false })"
        @replay="encounter = { ...$event, color: focused.color }"
      />
    </div>
  </aside>

  <aside class="right" :class="{ open: sheet === 'right', full: full === 'right' }">
    <button type="button" class="expand" :aria-pressed="full === 'right'" @click="toggleFull('right')">
      {{ full === 'right' ? '✕ Close right panel full screen' : '⛶ Full screen right panel' }}
    </button>
    <div class="panel switches">
      <template v-for="(layer, key) in LAYERS" :key="key">
        <button type="button" role="switch" :aria-checked="layers.on[key]" @click="layers.toggle(key)">
          <span class="swatch" :style="{ background: layer.color }"></span>
          {{ layer.label }}
          <span class="knob"></span>
        </button>
        <small v-if="layers.loading[key]">Loading…</small>
        <small v-else-if="layers.on[key] && layers.records[key]">
          <b class="num">{{ layers.records[key].length.toLocaleString() }}</b> shown · click a dot to track it
        </small>
        <small v-if="layers.notes[key]" class="message">{{ layers.notes[key] }}</small>
      </template>
    </div>
    <div class="panel tabs docktabs">
      <button type="button" :aria-pressed="dock === 'sky'" @click="toggleDock('sky')">
        ☾ Sky tonight
      </button>
      <button type="button" :aria-pressed="dock === 'nav'" @click="toggleDock('nav')">
        🧭 Navigation
      </button>
      <button type="button" :aria-pressed="dock === 'field'" @click="toggleDock('field')">
        🌱 My field
      </button>
      <button type="button" :aria-pressed="dock === 'asteroids'" @click="toggleDock('asteroids')">
        ☄ Asteroids
      </button>
      <button type="button" :aria-pressed="dock === 'watch'" @click="toggleDock('watch')">
        ★ Watchlist
        <span v-if="newAlerts" class="badge new">{{ newAlerts }}</span>
      </button>
      <button type="button" :aria-pressed="dock === 'reentry'" @click="toggleDock('reentry')">
        Re-entry
      </button>
    </div>
    <div v-if="dock" class="panel main">
      <SkyPanel v-if="dock === 'sky'" :tracked="tracked" @animate="animatePass" @show="showOnGlobe" />
      <NavigationPanel v-else-if="dock === 'nav'" @show="showOnGlobe" />
      <FieldPanel v-else-if="dock === 'field'" />
      <AsteroidPanel v-else-if="dock === 'asteroids'" />
      <WatchPanel v-else-if="dock === 'watch'" :watch="watchlist" @open="openById" @replay="replayAlert" />
      <ReentryPanel v-else @show="showOnGlobe" />
    </div>
  </aside>

  <nav class="phone-nav">
    <button type="button" :aria-pressed="sheet === 'left'" @click="toggleSheet('left')">
      🛰 Satellite
    </button>
    <button type="button" :aria-pressed="sheet === null" @click="sheet = null">🌍 Globe</button>
    <button type="button" :aria-pressed="sheet === 'right'" @click="toggleSheet('right')">
      ☾ Sky &amp; more
      <span v-if="newAlerts" class="badge new">{{ newAlerts }}</span>
    </button>
  </nav>
</template>
