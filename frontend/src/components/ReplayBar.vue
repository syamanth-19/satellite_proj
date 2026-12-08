<script setup>
import { WINDOW_SECONDS } from '../replay.js'

defineProps({ replay: { type: Object, required: true } })
defineEmits(['exit'])

const SPEEDS = [0.1, 1, 5]
</script>

<template>
  <div class="replay panel">
    <div class="replay-head">
      <span>
        <b :style="{ color: replay.colors[0] }">{{ replay.names[0] }}</b>
        and
        <b :style="{ color: replay.colors[1] }">{{ replay.names[1] }}</b>
      </span>
      <button type="button" class="action" @click="$emit('exit')">Back to live</button>
    </div>
    <p class="replay-numbers">
      <strong><span class="num">{{ replay.state.distanceKm?.toFixed(2) ?? '–' }} km</span> apart</strong>
      <span>
        {{ Math.abs(replay.state.seconds).toFixed(1) }} s
        {{ replay.state.seconds < 0 ? 'before' : 'after' }} closest approach
      </span>
    </p>
    <input
      type="range"
      aria-label="Time from closest approach, in seconds"
      :min="-WINDOW_SECONDS"
      :max="WINDOW_SECONDS"
      step="0.1"
      :value="replay.state.seconds"
      @input="replay.seek(Number($event.target.value))"
    />
    <div class="tabs">
      <button type="button" class="action" @click="replay.setPlaying(!replay.state.playing)">
        {{ replay.state.playing ? 'Pause' : 'Play' }}
      </button>
      <button type="button" class="action" @click="replay.seek(0)">Closest moment</button>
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
