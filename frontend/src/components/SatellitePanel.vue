<script setup>
import { ref } from 'vue'
import ApproachPanel from './ApproachPanel.vue'
import InfoPanel from './InfoPanel.vue'
import PassPanel from './PassPanel.vue'

defineProps({
  satellite: { type: Object, required: true },
  shownIds: { type: Set, required: true },
})
defineEmits(['show', 'replay'])

const TABS = { details: 'Details', passes: 'Passes', approaches: 'Close approaches' }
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
    <h2>{{ satellite.OBJECT_NAME }}</h2>
    <div class="tabs">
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
  </div>
</template>
