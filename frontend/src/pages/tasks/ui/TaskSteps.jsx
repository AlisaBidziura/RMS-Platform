import { usePoll } from '../../../shared/config/usePoll.js'

const labels = {
  MOVE_TO_PICKUP: 'К месту загрузки', WAIT_LOAD: 'Загрузка', MOVE_TO_DROP: 'Доставка',
  WAIT_UNLOAD: 'Выгрузка', MOVE_TO_ZONE: 'К зоне уборки', CLEANING: 'Уборка',
  RETURN_TO_BASE: 'На базу', MOVE_TO_TARGET: 'К месту назначения',
}

export function TaskSteps({ task, allowed, busy, confirmLoad }) {
  const { data, status, retry } = usePoll('/api/tasks/' + encodeURIComponent(task.id) + '/steps', 1500)
  const waiting = data.some(s => s.step_type === 'WAIT_LOAD' && s.status === 'В работе')
  return <section className="panel step-panel">
    <strong>{task.id} · {task.title}</strong>
    <p>{task.robotId} · {task.zone} · Приоритет — {task.priority}</p>
    {status === 'loading' && <p>Загрузка этапов…</p>}
    {status === 'error' && <button className="secondary-button" onClick={retry}>Не удалось обновить этапы. Повторить</button>}
    {status === 'ready' && !data.length && <p>Нет этапов</p>}
    <ol className="steps">{data.map(s => <li key={s.id} data-status={s.status}>
      <b>{s.order_index}. {labels[s.step_type] || s.step_type}</b><small>{s.status}</small>
    </li>)}</ol>
    {waiting && allowed && task.status === 'В работе' && status === 'ready' &&
      <button className="primary-button" disabled={busy} onClick={async () => { await confirmLoad(task); retry() }}>Подтвердить загрузку</button>}
  </section>
}
