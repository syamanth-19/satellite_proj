// The watchlist lives on the backend. This keeps the page in step and raises notifications.
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { addWatch, checkWatchlist, fetchWatchlist, markAlertsSeen, removeWatch } from './api.js'
import { localTime } from './format.js'
import { load, save } from './storage.js'

const POLL_MS = 30_000
const supported = typeof Notification !== 'undefined'

export function useWatchlist() {
  const state = shallowRef({ items: [], checking: false })
  const error = ref('')
  const permission = ref(supported ? Notification.permission : 'unsupported')

  const watchedIds = computed(() => new Set(state.value.items.map((item) => item.norad_id)))
  const newCount = computed(() =>
    state.value.items.reduce((sum, item) => sum + item.alerts.filter((a) => a.new).length, 0),
  )

  function notify() {
    if (permission.value !== 'granted') return
    const told = new Set(load('notified-alerts', []))
    for (const item of state.value.items) {
      for (const alert of item.alerts.filter((a) => a.new)) {
        const key = `${item.norad_id}:${alert.record.NORAD_CAT_ID}:${alert.time.slice(0, 15)}`
        if (told.has(key)) continue
        told.add(key)
        new Notification(`${alert.level === 'high' ? 'High' : 'Medium'} risk: ${item.name}`, {
          body: `${alert.record.OBJECT_NAME} passes ${alert.miss_km.toFixed(2)} km away, ${localTime(alert.time)}`,
        })
      }
    }
    save('notified-alerts', [...told].slice(-300))
  }

  async function run(request) {
    try {
      state.value = await request()
      error.value = ''
      notify()
    } catch (problem) {
      error.value = problem.message
    }
  }

  let timer
  onMounted(() => {
    run(fetchWatchlist)
    // Poll faster while a check is running.
    let ticks = 0
    timer = setInterval(() => {
      ticks += 1
      if (state.value.checking || (ticks * 5000) % POLL_MS === 0) run(fetchWatchlist)
    }, 5000)
  })
  onBeforeUnmount(() => clearInterval(timer))

  return {
    state,
    error,
    permission,
    watchedIds,
    newCount,
    toggle: (id) => run(() => (watchedIds.value.has(id) ? removeWatch(id) : addWatch(id))),
    remove: (id) => run(() => removeWatch(id)),
    markSeen: () => run(markAlertsSeen),
    checkNow: () => run(checkWatchlist),
    async askPermission() {
      permission.value = await Notification.requestPermission()
      notify()
    },
  }
}
