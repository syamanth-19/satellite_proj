// One marker per system, with its own shape and colour. NavIC wears the Indian tricolour.
import { SYSTEMS } from './navigation.js'

const SIZE = 64
const SIDES = { triangle: 3, diamond: 4, square: 4, pentagon: 5, hexagon: 6 }
const cache = new Map()

function polygon(context, sides, radius, turn) {
  context.beginPath()
  for (let i = 0; i < sides; i++) {
    const angle = turn + (i * 2 * Math.PI) / sides - Math.PI / 2
    context.lineTo(SIZE / 2 + radius * Math.cos(angle), SIZE / 2 + radius * Math.sin(angle))
  }
  context.closePath()
}

function circle(context, radius) {
  context.beginPath()
  context.arc(SIZE / 2, SIZE / 2, radius, 0, 2 * Math.PI)
}

function canvas(draw) {
  const element = document.createElement('canvas')
  element.width = element.height = SIZE
  draw(element.getContext('2d'))
  return element
}

/** The marker picture. `working` false draws it hollow. */
export function marker(system, working = true) {
  const key = `${system}-${working}`
  if (cache.has(key)) return cache.get(key)
  const { shape, color } = SYSTEMS[system]
  const image = canvas((context) => {
    context.lineJoin = 'round'
    if (shape === 'navic') {
      context.save()
      circle(context, 24)
      context.clip()
      ;['#ff9933', '#ffffff', '#138808'].forEach((band, i) => {
        context.fillStyle = working === false ? '#6b7280' : band
        context.fillRect(0, 8 + i * 16, SIZE, 16)
      })
      context.restore()
      circle(context, 5)
      context.fillStyle = '#000080'
      context.fill()
      circle(context, 26)
    } else {
      polygon(context, SIDES[shape], shape === 'square' ? 27 : 28, shape === 'square' ? Math.PI / 4 : 0)
      context.fillStyle = working === false ? '#6b7280' : color
      context.fill()
    }
    context.lineWidth = 9
    context.strokeStyle = '#000'
    context.stroke()
    context.lineWidth = 4
    context.strokeStyle = '#fff'
    context.stroke()
  })
  cache.set(key, image)
  return image
}

let ringImage
/** The ring that pulses around working NavIC satellites. */
export function ring() {
  ringImage ??= canvas((context) => {
    circle(context, 29)
    context.lineWidth = 3
    context.strokeStyle = SYSTEMS.navic.color
    context.stroke()
  })
  return ringImage
}
