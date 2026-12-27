import test from 'node:test'
import assert from 'node:assert/strict'
import { availableRobots, canManage, hourlyCounts, technical } from '../src/shared/config/operations.js'

const task = { id: 'T-1', robotId: 'R-1', status: 'Ожидает' }
const robot = { id: 'R-1', status: 'available' }

test('Инженер управляет роботом, сотрудник нет', () => {
  assert.ok(technical('Инженер'))
  assert.ok(technical('Администратор'))
  assert.equal(technical('Сотрудник'), false)
})
test('Сотрудник управляет только собственными задачами', () => {
  assert.equal(canManage('Сотрудник', task, []), false)
  assert.ok(canManage('Сотрудник', task, ['T-1']))
  assert.equal(canManage('Сотрудник', { ...task, isMine: false }, ['T-1']), false)
  assert.equal(canManage('Инженер', task, ['T-1']), false)
})
test('Завершённые задачи закрыты для изменений', () => {
  assert.ok(canManage('Администратор', task, []))
  for (const status of ['Завершена', 'Отменена']) assert.equal(canManage('Администратор', { ...task, status }, []), false)
})
test('Резервирование робота учитывает очередь и паузу', () => {
  for (const status of ['Ожидает','В работе','Требует внимания']) assert.deepEqual(availableRobots([robot], [{ ...task, status }]), [])
  assert.deepEqual(availableRobots([robot], [{ ...task, status: 'Завершена' }]), [robot])
})
test('Форма исключает недоступных роботов', () => {
  for (const status of ['charging','offline','warning','working']) assert.deepEqual(availableRobots([{ ...robot, status }], []), [])
})
test('График учитывает начало и конец суток', () => {
  const values = hourlyCounts(['00:00','03:59','04:00','23:59','25:00',''].map(time => ({ time })))
  assert.deepEqual(values.map(([, count]) => count), [2,1,0,0,0,1])
})
