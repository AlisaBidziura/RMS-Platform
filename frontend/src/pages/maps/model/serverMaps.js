import { demoMaps } from '../../../entities/map/model/demoMaps.js'
import { imageToWorld, normalizePositionSnapshot } from '../../../entities/map/index.js'

// Симулятор RMS задаёт обе оси в процентах от левого верхнего угла.
export function robotPositions(map, robots) {
  if (!map?.width) return new Map()
  const points = robots.flatMap(({ id, floor, x, y }) => {
    if (String(floor) !== String(map.floor) || !Number.isFinite(x) || !Number.isFinite(y)) return []
    const point = imageToWorld(map, { x: x * map.width / 100, y: y * map.height / 100 })
    return [{ robotId: id, mapId: map.uid, ...point }]
  })
  return new Map(normalizePositionSnapshot(points, [map]).map(p => [p.robotId, p]))
}

// Только исходные сетки из backend/static/maps имеют альтернативную схему.
const gridHashes = {
  1: '4916b3b853f17635a6a94e8d0200de488a59c4e0be07664c08b71fd9ff4100e3',
  2: 'e3a1edb4eab08ea79ebddf08803fbdee849a8aef6ada19c781ff75982b504ba7',
  3: '312d5b7029b6fb3dbb448d6429b54ac72e6ef384a2150b10495bcb1403955c8d',
}

export async function roomPlan(entry, url, signal) {
  const floor = String(entry.floor)
  if (url.pathname !== `/static/maps/floor-${floor}.png` || !gridHashes[floor] || !globalThis.crypto?.subtle) return
  const response = await fetch(url.href, { signal, cache: 'no-cache' })
  if (!response.ok) return
  const digest = await crypto.subtle.digest('SHA-256', await response.arrayBuffer())
  const hash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')
  if (hash !== gridHashes[floor]) return
  const { imageUrl, width, height } = demoMaps.find(item => item.floor === floor)
  return { imageUrl, width, height }
}

export async function loadPlan(entry, base, signal) {
  const url = new URL(entry.image_url, base)
  if (url.origin !== new URL(base).origin || !url.pathname.startsWith('/static/maps/')) {
    throw new Error('Недопустимый адрес плана')
  }
  const image = new Image()
  const cancel = () => image.removeAttribute('src')
  signal.addEventListener('abort', cancel, { once: true })
  try {
    const rooms = await roomPlan(entry, url, signal).catch(() => undefined)
    signal.throwIfAborted()
    image.src = url.href
    await image.decode()
    if (!image.naturalWidth || !image.naturalHeight) throw new Error('Пустой план')
    return {
      rooms, imageUrl: url.href, width: image.naturalWidth, height: image.naturalHeight,
      originX: 0, originY: 0, resolution: 1,
    }
  } finally {
    signal.removeEventListener('abort', cancel)
  }
}
