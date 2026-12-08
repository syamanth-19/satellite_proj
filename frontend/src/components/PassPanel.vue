<script setup>
import { computed, ref } from 'vue'
import { clockTime, localTime } from '../format.js'
import { toSatrec } from '../orbit.js'
import { predictPasses } from '../passes.js'
import { zoneAt, zoneName } from '../timezone.js'
import { useObserver } from '../useObserver.js'
import LocationPicker from './LocationPicker.vue'

const props = defineProps({ satellite: { type: Object, required: true } })

const { observer } = useObserver()
const timeZone = computed(() => observer.value && zoneAt(observer.value))

const result = computed(() =>
  observer.value ? predictPasses(toSatrec(props.satellite), observer.value, new Date()) : null,
)

const onlyVisible = ref(false)
const shown = computed(() => result.value?.passes.filter((p) => !onlyVisible.value || p.visible))

const minutes = (pass) => Math.max(1, Math.round((pass.end - pass.start) / 60_000))
</script>

<template>
  <LocationPicker />

  <p v-if="!result" class="hint">Choose your location to see upcoming passes.</p>
  <p v-else-if="result.alwaysUp" class="hint">Always above your horizon for the next 3 days.</p>
  <p v-else-if="!result.passes.length" class="hint">No pass above 10° in the next 3 days.</p>
  <template v-else>
    <p class="hint">Next 3 days, in {{ zoneName(timeZone) }} (the time at that place). Higher is easier to receive or see.</p>
    <label><input v-model="onlyVisible" type="checkbox" class="check" /> Only passes visible to the eye</label>
    <p v-if="!shown.length" class="hint">None in the next 3 days.</p>
    <ul class="results">
      <li v-for="pass in shown" :key="pass.start">
        <strong class="num">{{ localTime(pass.start, timeZone) }}</strong>
        <span><b class="num">{{ minutes(pass) }} min</b> · up to <b class="num">{{ Math.round(pass.maxElevation) }}°</b> · {{ pass.from }} → {{ pass.to }}</span>
        <span v-if="pass.visible" class="visible">
          👁 Visible {{ clockTime(pass.visible.start, timeZone) }}–{{ clockTime(pass.visible.end, timeZone) }},
          up to {{ Math.round(pass.visible.maxElevation) }}°
        </span>
        <small v-else-if="pass.hidden === 'daylight'">Not visible: the sky is too bright</small>
        <small v-else>Not visible: the satellite is in Earth's shadow</small>
      </li>
    </ul>
    <p class="hint">
      "Visible" means the sky is dark and the satellite is sunlit. It does not check brightness or
      clouds. The ISS is easy to see; most small satellites are too faint.
    </p>
  </template>
</template>
