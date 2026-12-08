<script setup>
import { ref } from 'vue'
import ApproachPanel from './ApproachPanel.vue'
import ChangesPanel from './ChangesPanel.vue'
import InfoPanel from './InfoPanel.vue'
import PassPanel from './PassPanel.vue'

defineProps({
  satellite: { type: Object, required: true },
  shownIds: { type: Set, required: true },
  watched: { type: Boolean, required: true },
})
defineEmits(['show', 'replay', 'toggle-watch'])

const TABS = { details: 'Details', passes: 'Passes', approaches: 'Close approaches', changes: 'Orbit changes' }
const tab = ref('details')
// Pass predictions are only computed once their tab has been opened.
const passesOpened = ref(false)

function open(key) {
  tab.value = key
  if (key === 'passes') passesOpened.value = true
}
</script>

<template>
  <div class="panel">
    <div class="panel-head">
      <h2>{{ satellite.OBJECT_NAME }}</h2>
      <button type="button" class="action" :aria-pressed="watched" @click="$emit('toggle-watch')">
        {{ watched ? '★ Watching' : '☆ Watch' }}
      </button>
    </div>
    <div class="tabs main-tabs">
      <button
        v-for="(label, key) in TABS"
        :key="key"
        type="button"
        :aria-pressed="tab === key"
        @click="open(key)"
      >
        {{ label }}
      </button>
    </div>
    <div v-show="tab === 'details'"><InfoPanel :satellite="satellite" /></div>
    <div v-if="passesOpened" v-show="tab === 'passes'"><PassPanel :satellite="satellite" /></div>
    <div v-show="tab === 'approaches'">
      <ApproachPanel :satellite="satellite" :shown-ids="shownIds" @show="$emit('show', $event)"
        @replay="$emit('replay', $event)"
      />
    </div>
    <div v-show="tab === 'changes'"><ChangesPanel :satellite="satellite" /></div>
  </div>
</template>
