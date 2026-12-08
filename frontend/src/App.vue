<script setup>
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { fetchCatalog, searchSatellites } from './api.js'
import GlobeView from './components/GlobeView.vue'
import SatellitePanel from './components/SatellitePanel.vue'
import SearchBox from './components/SearchBox.vue'
import TrackedList from './components/TrackedList.vue'

const ISS_NUMBER = '25544'
// One colour per satellite, which also limits how many can be shown at once.
const COLORS = [
  '#22d3ee', '#facc15', '#f472b6', '#4ade80', '#fb923c',
  '#a78bfa', '#f87171', '#60a5fa', '#e2e8f0', '#a3e635',
]

const tracked = shallowRef([]) // [{ record, color }]
const focusedId = ref(null)
const error = ref('')
const shownIds = computed(() => new Set(tracked.value.map((item) => item.record.NORAD_CAT_ID)))

const encounter = shallowRef(null) // the close approach being replayed
watch(focusedId, () => (encounter.value = null))

const showAll = ref(false)
const catalog = shallowRef(null) // every active satellite, downloaded on first use
const loadingAll = ref(false)

async function toggleAll() {
  error.value = ''
  showAll.value = !showAll.value
  if (!showAll.value || catalog.value || loadingAll.value) return
  loadingAll.value = true
  try {
    catalog.value = (await fetchCatalog()).records
  } catch (problem) {
    error.value = problem.message
    showAll.value = false
  } finally {
    loadingAll.value = false
  }
}

const focused = computed(() =>
  tracked.value.find((item) => item.record.NORAD_CAT_ID === focusedId.value),
)

function add(record, { focus = true } = {}) {
  error.value = ''
  const id = record.NORAD_CAT_ID
  if (!tracked.value.some((item) => item.record.NORAD_CAT_ID === id)) {
    const color = COLORS.find((c) => tracked.value.every((item) => item.color !== c))
    if (!color) {
      error.value = `You can show ${COLORS.length} satellites at once. Remove one first.`
      return
    }
    tracked.value = [...tracked.value, { record, color }]
  }
  if (focus) focusedId.value = id
}

function remove(id) {
  error.value = ''
  tracked.value = tracked.value.filter((item) => item.record.NORAD_CAT_ID !== id)
  if (focusedId.value === id) {
    focusedId.value = tracked.value.at(-1)?.record.NORAD_CAT_ID ?? null
  }
}

// Start by showing the International Space Station.
onMounted(async () => {
  try {
    const data = await searchSatellites(ISS_NUMBER)
    if (!tracked.value.length && data.results[0]) add(data.results[0])
  } catch (problem) {
    error.value = problem.message
  }
})
</script>

<template>
  <GlobeView
    :tracked="tracked"
    :focused-id="focusedId"
    :all-records="showAll ? catalog : null"
    :encounter="encounter"
    @pick="add"
    @exit-replay="encounter = null"
  />
  <div class="all-switch panel">
    <button type="button" role="switch" :aria-checked="showAll" @click="toggleAll">
      <span class="knob"></span>
      All satellites
    </button>
    <small v-if="showAll">
      {{ loadingAll ? 'Loading…' : `${catalog.length.toLocaleString()} shown · click a dot to track it` }}
    </small>
  </div>
  <aside>
    <SearchBox @select="add" />
    <p v-if="error" class="panel message">{{ error }}</p>
    <TrackedList
      v-if="tracked.length"
      :tracked="tracked"
      :focused-id="focusedId"
      @focus="focusedId = $event"
      @remove="remove"
    />
    <SatellitePanel v-if="focused" :key="focusedId" :satellite="focused.record" :shown-ids="shownIds" @show="add($event, { focus: false })"
      @replay="encounter = { ...$event, color: focused.color }"
    />
  </aside>
</template>
