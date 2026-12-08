import 'cesium/Build/Cesium/Widgets/widgets.css'
import { createApp } from 'vue'
import App from './App.vue'
import './style.css'
// Fonts are bundled, so they work without internet.
import '@fontsource/orbitron/latin-700.css'
import '@fontsource/rajdhani/latin-500.css'
import '@fontsource/rajdhani/latin-600.css'
import '@fontsource/rajdhani/latin-700.css'
import './theme.css'

createApp(App).mount('#app')
