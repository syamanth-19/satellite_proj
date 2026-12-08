// Which navigation systems are switched on. Shared by the panel and the globe.
import { computed, reactive, ref, shallowRef } from 'vue'
import { fetchNavigation } from './api.js'
import { prepare, SYSTEMS } from './navigation.js'

const data = shallowRef(null) // { navic: [{system, record, satrec}], ... }
const checked = ref('')
const message = ref('')
const on = reactive(Object.fromEntries(Object.keys(SYSTEMS).map((key) => [key, false])))
const orbits = ref(false)
const labels = ref(true)
const camera = shallowRef(null) // { to: 'india' | 'satellites' }, a new object each time
let opened = false
let loading = null

const chosen = computed(() =>
  data.value ? Object.keys(SYSTEMS).filter((key) => on[key]).flatMap((key) => data.value[key]) : [],
)

function load() {
  loading ??= fetchNavigation().then(
    (result) => {
      data.value = prepare(result.systems)
      checked.value = result.navic_checked
      message.value = ''
    },
    (problem) => {
      message.value = problem.message
      loading = null // try again next time
    },
  )
  return loading
}

/** The first time the panel opens, NavIC is switched on. */
function open() {
  if (!opened) on.navic = true
  opened = true
  return load()
}

const setAll = (value) => Object.keys(on).forEach((key) => (on[key] = value))

const goTo = (to) => (camera.value = { to })

export const useNavigation = () => ({
  data, checked, message, on, orbits, labels, chosen, camera, open, setAll, goTo,
})
