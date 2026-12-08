// Where the viewer is standing. Shared, so every panel uses the same place.
import { computed, ref, watch } from 'vue'
import { load, save } from './storage.js'

const KEY = 'observer-location'
const saved = load(KEY, null)
const latitude = ref(saved?.latitude ?? '')
const longitude = ref(saved?.longitude ?? '')

const observer = computed(() => {
  const lat = latitude.value
  const lon = longitude.value
  const valid = typeof lat === 'number' && typeof lon === 'number'
  return valid && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { latitude: lat, longitude: lon } : null
})

watch(observer, (value) => value && save(KEY, value))

export const useObserver = () => ({ latitude, longitude, observer })
