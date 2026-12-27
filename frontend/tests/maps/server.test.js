import test from 'node:test'
import assert from 'node:assert/strict'
import { robotPositions, loadPlan } from '../../src/pages/maps/model/serverMaps.js'
import { getMapMarker } from '../../src/entities/map/index.js'

const map = { uid: 'm2', floor: 2, imageUrl: '/static/maps/new.png',
  width: 1200, height: 800, originX: 0, originY: 0, resolution: 1 }

test('Координаты WebSocket пересчитываются по обеим осям плана', () => {
  const robots = [{ id: 'R', floor: '2', x: 25, y: 75 }]
  assert.deepEqual(getMapMarker(map, robotPositions(map, robots).get('R')), { x: 300, y: 600, rotation: null })
})

test('Нет маркера до телеметрии, вне плана и на другом этаже', () => {
  assert.equal(robotPositions(map, [
    { id: 'A', floor: 2 }, { id: 'B', floor: 2, x: -1, y: 50 },
    { id: 'C', floor: 1, x: 50, y: 50 },
  ]).size, 0)
})

test('Серверный план первого этажа доступен при ошибке четвёртого', async t => {
  const original = globalThis.Image
  t.after(() => { if (original) globalThis.Image = original
    else delete globalThis.Image })
  globalThis.Image = class {
    naturalWidth = 1200
    naturalHeight = 800
    async decode() { if (this.src.endsWith('404.png')) throw new Error('404') }
  }
  const base = 'http://localhost:8000'
  const signal = new AbortController().signal
  const first = loadPlan({ floor: 1, image_url: map.imageUrl }, base, signal)
  await assert.rejects(loadPlan({ floor: 4, image_url: '/static/maps/404.png' }, base, signal))
  assert.equal((await first).imageUrl, base + map.imageUrl)
})

test('Замена сетки под тем же именем отключает схему кабинетов', async t => {
  const { roomPlan } = await import('../../src/pages/maps/model/serverMaps.js')
  const { readFile } = await import('node:fs/promises')
  const url = new URL('http://localhost:8000/static/maps/floor-1.png')
  const bytes = await readFile(new URL('./fixtures/floor-1.png', import.meta.url))
  t.mock.method(globalThis, 'fetch', async () => new Response(bytes))
  const signal = new AbortController().signal
  assert.equal((await roomPlan({ floor: 1 }, url, signal)).width, 800)
  bytes[0] ^= 1
  assert.equal(await roomPlan({ floor: 1 }, url, signal), undefined)
})
