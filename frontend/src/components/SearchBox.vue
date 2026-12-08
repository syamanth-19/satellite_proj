<script setup>
import { ref, watch } from 'vue'
import { searchSatellites } from '../api.js'

const emit = defineEmits(['select'])

const query = ref('')
const results = ref([])
const message = ref('')

watch(query, (text, _old, onCleanup) => {
  results.value = []
  message.value = ''
  if (!text.trim()) return

  // Wait for a pause in typing, and drop answers to older queries.
  const controller = new AbortController()
  const timer = setTimeout(async () => {
    try {
      const data = await searchSatellites(text, controller.signal)
      results.value = data.results
      if (!data.results.length) message.value = 'No satellite found.'
    } catch (error) {
      if (error.name !== 'AbortError') message.value = error.message
    }
  }, 250)

  onCleanup(() => {
    clearTimeout(timer)
    controller.abort()
  })
})

function choose(record) {
  emit('select', record)
  query.value = ''
}
</script>

<template>
  <div class="panel">
    <input
      v-model="query"
      type="search"
      placeholder="Search by name or NORAD number"
      aria-label="Search satellites"
      @keydown.enter="results.length && choose(results[0])"
    />
    <p v-if="message" class="message">{{ message }}</p>
    <ul v-if="results.length">
      <li v-for="record in results" :key="record.NORAD_CAT_ID">
        <button type="button" @click="choose(record)">
          <span>{{ record.OBJECT_NAME }}</span>
          <small>{{ record.NORAD_CAT_ID }}</small>
        </button>
      </li>
    </ul>
  </div>
</template>
