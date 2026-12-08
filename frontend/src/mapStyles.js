// Online maps that need no API key. Each is drawn over the bundled offline map,
// so the globe still shows something without internet.
import { Credit, ImageryLayer, UrlTemplateImageryProvider } from 'cesium'

const sentinel = {
  url: 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/g/{z}/{y}/{x}.jpg',
  maximumLevel: 14,
  // Required by the licence, which also limits this map to non-commercial use.
  credit:
    'EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2024)',
}

const blackMarble = {
  url: 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png',
  maximumLevel: 8,
  credit: 'Black Marble imagery: NASA Global Imagery Browse Services (GIBS)',
}

export const MAP_STYLES = {
  dark: { label: 'Dark', poleBrightness: 0.25, source: sentinel, look: { brightness: 0.7, saturation: 0.35, contrast: 1.15 } },
  satellite: { label: 'Satellite', poleBrightness: 0.6, source: sentinel, look: {} },
  night: { label: 'Night lights', poleBrightness: 0.2, source: blackMarble, look: {} },
}

export function createLayer(key) {
  const { source, look } = MAP_STYLES[key]
  const provider = new UrlTemplateImageryProvider({ ...source, credit: new Credit(source.credit) })
  return new ImageryLayer(provider, look)
}
