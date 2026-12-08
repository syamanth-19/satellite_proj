<script setup>
import { computed } from 'vue'
import { SYSTEMS } from '../navigation.js'
import { marker } from '../navMarkers.js'
import { useNavigation } from '../useNavigation.js'
import PositionPlanner from './PositionPlanner.vue'

defineEmits(['show'])

const { data, checked, message, on, orbits, labels, chosen, open, setAll, goTo } = useNavigation()
open()

const icons = Object.fromEntries(Object.keys(SYSTEMS).map((key) => [key, marker(key).toDataURL()]))
const selected = computed(() => Object.keys(SYSTEMS).filter((key) => on[key]))
const inUse = (key) => data.value[key].filter((s) => s.record.working !== false).length
const status = (working) => {
  if (working === null) return 'Status unknown'
  return working ? 'In use' : 'Not used for positioning'
}
</script>

<template>
  <p v-if="message" class="message">{{ message }}</p>
  <p v-else-if="!data" class="hint">Loading navigation satellites…</p>
  <template v-else>
    <p class="hint">Switch on one or more countries to show their satellites on the globe.</p>
    <div class="systems">
      <button
        v-for="(system, key) in SYSTEMS"
        :key="key"
        type="button"
        role="switch"
        :aria-checked="on[key]"
        @click="on[key] = !on[key]"
      >
        <img :src="icons[key]" alt="" />
        <span>
          <strong>{{ system.flag }} {{ system.country }} · {{ system.name }}</strong>
          <small><b class="num">{{ inUse(key) }}</b> of {{ data[key].length }} in use</small>
        </span>
        <span class="knob"></span>
      </button>
    </div>
    <div class="row">
      <button type="button" class="action" @click="setAll(true)">All countries</button>
      <button type="button" class="action" @click="setAll(false)">None</button>
    </div>
    <div class="row">
      <button type="button" class="action" :disabled="!chosen.length" @click="goTo('india')">
        India close-up
      </button>
      <button type="button" class="action" :disabled="!chosen.length" @click="goTo('satellites')">
        See the satellites
      </button>
    </div>
    <label><input v-model="labels" type="checkbox" class="check" /> Show satellite names</label>
    <label><input v-model="orbits" type="checkbox" class="check" /> Show orbit rings</label>

    <p v-if="on.navic" class="hint">
      On the globe: tricolour markers are NavIC, pulsing ones are in use. Green figure-8 lines are
      the path under each one over a day, and the saffron circle is the area NavIC serves.
    </p>

    <details v-for="key in selected" :key="key" :open="key === 'navic'">
      <summary>{{ SYSTEMS[key].name }} satellites ({{ data[key].length }})</summary>
      <ul class="results">
        <li v-for="satellite in data[key]" :key="satellite.record.NORAD_CAT_ID">
          <button type="button" @click="$emit('show', satellite.record)">
            <span>{{ satellite.record.OBJECT_NAME }}</span>
            <small :class="{ num: satellite.record.working }">{{ status(satellite.record.working) }}</small>
          </button>
        </li>
      </ul>
    </details>
    <p v-if="on.navic" class="hint">
      NavIC status is from news reports of ISRO's announcement, checked {{ checked }}. Other lists
      are CelesTrak's working satellites, which may include a few that are out of service.
    </p>

    <PositionPlanner />
  </template>
</template>
