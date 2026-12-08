// Cesium loads workers and textures at runtime, so they must be served as static files.
import { cpSync } from 'node:fs'

for (const folder of ['Assets', 'ThirdParty', 'Widgets', 'Workers']) {
  cpSync(`node_modules/cesium/Build/Cesium/${folder}`, `public/cesium/${folder}`, { recursive: true })
}
