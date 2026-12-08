<script setup>
defineProps({
  tracked: { type: Array, required: true },
  focusedId: { type: Number, default: null },
})
defineEmits(['focus', 'remove'])
</script>

<template>
  <ul class="panel tracked" aria-label="Satellites on the globe">
    <li v-for="{ record, color } in tracked" :key="record.NORAD_CAT_ID">
      <button
        type="button"
        class="name"
        :aria-pressed="record.NORAD_CAT_ID === focusedId"
        @click="$emit('focus', record.NORAD_CAT_ID)"
      >
        <i :style="{ background: color }"></i>
        {{ record.OBJECT_NAME }}
      </button>
      <button
        type="button"
        class="remove"
        :aria-label="`Remove ${record.OBJECT_NAME}`"
        @click="$emit('remove', record.NORAD_CAT_ID)"
      >
        ×
      </button>
    </li>
  </ul>
</template>
