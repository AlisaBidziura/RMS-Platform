export const admin = 'Администратор'
export const employee = 'Сотрудник'
export const terminal = task => ['Завершена', 'Отменена'].includes(task.status)
export const technical = role => role === admin || role === 'Инженер'

export function availableRobots(robots, tasks) {
  const reserved = new Set(tasks.filter(t => !terminal(t)).map(t => t.robotId))
  return robots.filter(r => r.status === 'available' && !reserved.has(r.id))
}

export function canManage(role, task, owned) {
  return !terminal(task) && (role === admin || (role === employee && (task.isMine ?? owned.includes(task.id))))
}

export function hourlyCounts(tasks) {
  const counts = Array(6).fill(0)
  for (const { time } of tasks) {
    if (/^([01]\d|2[0-3]):[0-5]\d/.test(time)) counts[Math.floor(Number(time.slice(0, 2)) / 4)]++
  }
  return counts.map((n, i) => [String(i * 4).padStart(2, '0'), n])
}
