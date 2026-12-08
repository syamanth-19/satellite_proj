// Switches for the whole-catalog dots. Each catalog is downloaded when first switched on.
import { reactive, shallowReactive } from 'vue'
import { fetchCatalog } from './api.js'
import { LAYERS } from './layers.js'

export function useLayers() {
  const on = reactive({ satellites: false, debris: false })
  const loading = reactive({ satellites: false, debris: false })
  const records = shallowReactive({ satellites: null, debris: null })
  const notes = reactive({ satellites: '', debris: '' })

  async function toggle(layer) {
    on[layer] = !on[layer]
    notes[layer] = ''
    if (!on[layer] || records[layer] || loading[layer]) return
    loading[layer] = true
    try {
      const data = await fetchCatalog(LAYERS[layer].kind)
      records[layer] = data.records
      if (!data.full_catalog) notes[layer] = 'Only four debris clouds: Space-Track is unavailable.'
    } catch (problem) {
      on[layer] = false
      notes[layer] = problem.message
    } finally {
      loading[layer] = false
    }
  }

  return { on, loading, records, notes, toggle }
}
