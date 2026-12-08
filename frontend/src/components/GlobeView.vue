<script setup>
import {
  ArcType,
  buildModuleUrl,
  CallbackPositionProperty,
  Cartesian2,
  Cartesian3,
  Color,
  ImageryLayer,
  JulianDate,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  TileMapServiceImageryProvider,
  Viewer,
} from 'cesium'
import { onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { showAllSatellites } from '../allSatellites.js'
import { touchDevice } from '../device.js'
import { LAYERS } from '../layers.js'
import { createLayer, MAP_STYLES } from '../mapStyles.js'
import { showNavigation } from '../navLayer.js'
import { orbitTrack, positionAt, toSatrec } from '../orbit.js'
import { startPassReplay } from '../passReplay.js'
import { startReplay } from '../replay.js'
import { useNavigation } from '../useNavigation.js'
import { useObserver } from '../useObserver.js'
import PassReplayBar from './PassReplayBar.vue'
import ReplayBar from './ReplayBar.vue'

const props = defineProps({
  tracked: { type: Array, required: true },
  focusedId: { type: Number, default: null },
  satellitesDots: { type: Array, default: null },
  debrisDots: { type: Array, default: null },
  encounter: { type: Object, default: null },
})
const emit = defineEmits(['pick', 'exit-replay'])

const replay = shallowRef(null)
const navigation = useNavigation()
const { observer } = useObserver()
let removeNavigation = null

const container = ref(null)
const mapStyle = ref('dark')
let viewer
let mapLayer
let timer
let clicks
const removeDots = {} // one entry per layer that is on screen

const toCartesian = (p) => Cartesian3.fromDegrees(p.longitude, p.latitude, p.altitudeKm * 1000)

function showMap(key) {
  if (mapLayer) viewer.imageryLayers.remove(mapLayer)
  mapLayer = viewer.imageryLayers.add(createLayer(key))
  // The online maps stop short of the poles, so tone the offline map to match.
  const base = viewer.imageryLayers.get(0)
  base.brightness = MAP_STYLES[key].poleBrightness
  base.saturation = 0.4
}

/** Much less work for the graphics chip, for a slightly softer picture. */
function makeLighter() {
  // A phone screen has about 3 real pixels per point. Draw 1.25, not all of them.
  viewer.resolutionScale = Math.min(window.devicePixelRatio, 1.25)
  viewer.targetFrameRate = 30
  viewer.scene.msaaSamples = 1
  viewer.scene.fog.enabled = false
  viewer.scene.globe.maximumScreenSpaceError = 2.5
}

function drawSatellite({ record, color }, focused) {
  const satrec = toSatrec(record)
  const now = new Date()
  if (!positionAt(satrec, now)) return

  const track = orbitTrack(satrec, record, now)
  const paint = Color.fromCssColorString(color)

  viewer.entities.add({
    position: new CallbackPositionProperty((time) => {
      const point = positionAt(satrec, JulianDate.toDate(time))
      return point ? toCartesian(point) : undefined
    }, false),
    point: { pixelSize: focused ? 13 : 9, color: paint, outlineColor: Color.BLACK, outlineWidth: 2 },
    label: { text: record.OBJECT_NAME, font: '14px sans-serif', pixelOffset: new Cartesian2(0, -22) },
  })
  // The orbit in space.
  viewer.entities.add({
    polyline: {
      positions: track.map(toCartesian),
      width: focused ? 2.5 : 1.5,
      material: paint.withAlpha(focused ? 1 : 0.6),
      arcType: ArcType.NONE,
    },
  })
  // Only the focused satellite gets its path on the ground, to avoid clutter.
  if (focused) {
    viewer.entities.add({
      polyline: {
        positions: Cartesian3.fromDegreesArray(track.flatMap((p) => [p.longitude, p.latitude])),
        width: 1,
        material: paint.withAlpha(0.5),
      },
    })
  }
}

function draw() {
  if (replay.value) return
  viewer.entities.removeAll()
  for (const item of props.tracked) {
    drawSatellite(item, item.record.NORAD_CAT_ID === props.focusedId)
  }
}

function flyToFocused() {
  if (replay.value) return
  const item = props.tracked.find((t) => t.record.NORAD_CAT_ID === props.focusedId)
  if (!item) return
  const current = positionAt(toSatrec(item.record), new Date())
  if (!current) return
  const height = Math.max(current.altitudeKm * 2000, 12_000_000)
  viewer.camera.flyTo({
    destination: Cartesian3.fromDegrees(current.longitude, current.latitude, height),
  })
}

function updateDots(layer) {
  removeDots[layer]?.()
  const records = props[`${layer}Dots`]
  // The dots show the present, so they are hidden while replaying another moment.
  const show = records && !replay.value
  // Faded while navigation satellites are shown, so those stand out.
  const alpha = navigation.chosen.value.length ? 0.1 : 0.8
  removeDots[layer] = show ? showAllSatellites(viewer, records, LAYERS[layer].color, alpha) : null
}

const updateAllDots = () => Object.keys(LAYERS).forEach(updateDots)

function updateNavigation() {
  removeNavigation?.()
  const satellites = navigation.chosen.value
  removeNavigation =
    satellites.length && !replay.value
      ? showNavigation(viewer, {
          satellites,
          orbits: navigation.orbits.value,
          labels: navigation.labels.value,
          place: observer.value,
        })
      : null
}

// Navigation satellites are far out, so the camera has to step well back to see them.
// The close-up shows NavIC's paths and service area instead.
function lookFrom(to) {
  const [longitude, latitude, height] = to === 'india' ? [80, 12, 17_000_000] : [80, 8, 90_000_000]
  viewer.camera.flyTo({ destination: Cartesian3.fromDegrees(longitude, latitude, height) })
}

function updateReplay() {
  const wasReplaying = Boolean(replay.value)
  replay.value?.stop()
  const start = props.encounter?.pass ? startPassReplay : startReplay
  replay.value = props.encounter ? start(viewer, props.encounter) : null
  updateAllDots()
  updateNavigation()
  if (wasReplaying && !replay.value) {
    draw()
    flyToFocused()
  }
}

onMounted(() => {
  viewer = new Viewer(container.value, {
    // Bundled offline map, so no Cesium account or API key is needed.
    baseLayer: ImageryLayer.fromProviderAsync(
      TileMapServiceImageryProvider.fromUrl(buildModuleUrl('Assets/Textures/NaturalEarthII')),
    ),
    animation: false,
    baseLayerPicker: false,
    fullscreenButton: false,
    geocoder: false,
    homeButton: false,
    infoBox: false,
    navigationHelpButton: false,
    sceneModePicker: false,
    selectionIndicator: false,
    timeline: false,
    shouldAnimate: true,
  })
  if (touchDevice) {
    makeLighter()
  } else {
    // Render at the screen's real resolution and load more detailed map tiles.
    viewer.useBrowserRecommendedResolution = false
    viewer.scene.globe.maximumScreenSpaceError = 1.5
  }
  showMap(mapStyle.value)
  clicks = new ScreenSpaceEventHandler(viewer.scene.canvas)
  clicks.setInputAction(({ position }) => {
    // Only the "all satellites" dots carry an orbit record as their id.
    const record = viewer.scene.pick(position)?.id
    if (record?.NORAD_CAT_ID && !replay.value) emit('pick', record)
  }, ScreenSpaceEventType.LEFT_CLICK)
  updateAllDots()
  updateNavigation()
  draw()
  flyToFocused()
  // Move the orbit line along as time passes.
  timer = setInterval(draw, 60_000)
})

onBeforeUnmount(() => {
  clearInterval(timer)
  clicks.destroy()
  Object.values(removeDots).forEach((remove) => remove?.())
  removeNavigation?.()
  viewer.destroy()
})

watch(mapStyle, showMap)
watch([navigation.chosen, navigation.orbits, navigation.labels, observer], updateNavigation)
watch(
  () => navigation.chosen.value.length > 0,
  (shown) => {
    updateAllDots()
    if (shown && !replay.value) lookFrom('satellites')
  },
)
watch(navigation.camera, (request) => request && lookFrom(request.to))
watch(() => props.encounter, updateReplay)
watch(() => props.satellitesDots, () => updateDots('satellites'))
watch(() => props.debrisDots, () => updateDots('debris'))
watch(() => [props.tracked, props.focusedId], draw)
watch(() => props.focusedId, flyToFocused)
</script>

<template>
  <div ref="container" class="globe"></div>
  <component
    :is="replay.kind === 'pass' ? PassReplayBar : ReplayBar"
    v-if="replay"
    :replay="replay"
    @exit="emit('exit-replay')"
  />
  <div class="map-switch panel" role="group" aria-label="Map style">
    <button
      v-for="(style, key) in MAP_STYLES"
      :key="key"
      type="button"
      :aria-pressed="mapStyle === key"
      @click="mapStyle = key"
    >
      {{ style.label }}
    </button>
  </div>
</template>
