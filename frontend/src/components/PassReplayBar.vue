<script setup>
import { computed } from 'vue'
import { localTime } from '../format.js'
import { compassName } from '../passes.js'
import { zoneName } from '../timezone.js'
import SkyChart from './SkyChart.vue'

const props = defineProps({ replay: { type: Object, required: true } })
defineEmits(['exit'])

const SPEEDS = [1, 10, 30]
const sky = computed(() => props.replay.state.sky)
</script>

<template>
  <div class="replay panel">
    <div class="replay-head">
      <b :style="{ color: replay.color }">{{ replay.name }}</b>
      <button type="button" class="action" @click="$emit('exit')">Back to live</button>
    </div>
    <div class="pass-now">
      <SkyChart :path="replay.path" :now="sky" />
      <div>
        <strong class="num">{{ localTime(replay.state.time, replay.timeZone) }}</strong>
        <small>{{ zoneName(replay.timeZone, new Date(replay.state.time)) }}</small>
        <span v-if="sky.elevation >= 0">
          <b class="num">{{ Math.round(sky.elevation) }}°</b> up in the {{ compassName(sky.azimuth) }}
        </span>
        <span v-else>Below your horizon</span>
        <span><b class="num">{{ Math.round(sky.distanceKm).toLocaleString() }} km</b> from you</span>
        <span :class="{ visible: sky.visible }">{{ sky.status }}</span>
      </div>
    </div>
    <input
      type="range"
      aria-label="Time during the pass"
      min="0"
      :max="replay.duration"
      step="1"
      :value="replay.state.seconds"
      @input="replay.seek(Number($event.target.value))"
    />
    <div class="tabs">
      <button type="button" class="action" @click="replay.setPlaying(!replay.state.playing)">
        {{ replay.state.playing ? 'Pause' : 'Play' }}
      </button>
      <button type="button" class="action" @click="replay.seek(replay.visibleFrom)">First seen</button>
      <button type="button" class="action" @click="replay.seek(replay.highest)">Highest</button>
      <button
        v-for="speed in SPEEDS"
        :key="speed"
        type="button"
        :aria-pressed="replay.state.speed === speed"
        @click="replay.setSpeed(speed)"
      >
        {{ speed }}×
      </button>
    </div>
  </div>
</template>
