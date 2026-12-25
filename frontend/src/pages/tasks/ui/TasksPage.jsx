import { availableRobots, canManage, admin, employee } from '../../../shared/config/operations.js'
import { TaskSteps } from './TaskSteps.jsx'
import { useState } from 'react'
import { Bot, Plus } from 'lucide-react'
import { Badge, EmptyState, PageHeading, SectionHeader } from '../../../shared/ui/index.js'
import { request } from '../../../shared/config/client.js'
import { taskClass } from '../../../entities/task/index.js'

export function TasksPage({
  role, owned, remember,
  tasks,
  setTasks,
  robots,
  notify
}) {
  const canEdit = [admin, employee].includes(role)
  const [priority, setPriority] = useState('Обычный')
  const [expanded, setExpanded] = useState(null)
  const [error, setError] = useState('')
  const free = availableRobots(robots, tasks)
  const [saving, setSaving] = useState(false)
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [kind, setKind] = useState('Уборка');
  const [robotId, setRobotId] = useState('');
  const [zone, setZone] = useState('');
  const [filter, setFilter] = useState('Все');
  // Список роботов загружается асинхронно, поэтому начальный выбор вычисляется при рендере.
  const selectedRobotId = free.some(r => r.id === robotId) ? robotId : '';
  const addTask = async e => {
    e.preventDefault();
    if (saving || !canEdit || !title.trim() || !zone.trim()) return;
    const finalRobotId = selectedRobotId;
    if (!finalRobotId) {
      notify("Ошибка: нет доступных роботов");
      return;
    }
    setError('')
    setSaving(true)
    const payload = {
      title: title.trim(),
      kind,
      robotId: finalRobotId,
      priority, zone: zone.trim()
    };
    try {
      const response = await request(`/api/tasks`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
      });
      const createdTask = await response.json();
      setTasks(current => [createdTask, ...current.filter(item => item.id !== createdTask.id)])
      remember(createdTask.id)
      setFilter('Все')
      setExpanded(createdTask.id)
      setRobotId('')
      setZone('')
      setPriority('Обычный')
      setTitle('')
      setShowForm(false);
      notify(`Задача ${createdTask.id} создана`);
    } catch (error) {
      setError(error.message)
      notify(error.message)
    } finally {
      setSaving(false)
    }
  };
  async function changeStatus(t, next) {
    if (saving || !canManage(role, t, owned)) return
    const load = next === 'load'
    if (role !== admin && !load && next !== 'Отменена') return
    if (!window.confirm(t.id + ' · ' + (load ? 'Подтвердить загрузку?' : 'Изменить статус на «' + next + '»?'))) return
    setSaving(true)
    setError('')
    try {
      const response = await request('/api/tasks/' + encodeURIComponent(t.id) + (load ? '/confirm-load' : ''), load
        ? { method: 'POST' }
        : { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: next }) })
      const data = await response.json()
      const updated = load ? data.task : data
      setTasks(current => current.map(item => item.id === updated.id ? updated : item))
      notify(data.message || 'Статус обновлён')
    } catch (err) {
      setError(err.message)
      notify(err.message)
    } finally { setSaving(false) }
  }
  const shown = tasks.filter(t => filter === 'Все' || t.status === filter);
  const current = shown.find(t => t.id === expanded)
  return <>
      <PageHeading eyebrow="ПЛАНИРОВАНИЕ РАБОТ" title="Задачи" description="Создавайте задания, назначайте роботов и отслеживайте выполнение." action={canEdit && <button className="primary-button" onClick={() => setShowForm(!showForm)}><Plus size={17} /> Новая задача</button>} />
      {error && <p role="alert" className="live-warning">{error}</p>}
      {role === employee && <p className="muted">Управление доступно для задач, созданных вами в этой сессии браузера.</p>}
      {showForm && <form className="panel task-form" onSubmit={addTask}>
        <SectionHeader title="Новая задача" />
        <div className="form-grid">
          <label>Название<input maxLength={255} value={title} onChange={e => setTitle(e.target.value)} placeholder="Например, доставка документов" required /></label>
          <label>Тип задачи<select value={kind} onChange={e => setKind(e.target.value)}>
              <option>Уборка</option>
              <option>Доставка</option>
              <option>Патрулирование</option>
              <option>Зарядка</option>
            </select></label>
          <label>Приоритет<select value={priority} onChange={e => setPriority(e.target.value)}><option>Обычный</option><option>Высокий</option></select></label>
          <label>Назначить робота<select value={selectedRobotId} onChange={e => {
            const id = e.target.value
            setRobotId(id)
            const robot = free.find(r => r.id === id)
            if (!zone || /^Этаж \d+ · Главный коридор$/.test(zone)) setZone(robot ? 'Этаж ' + robot.floor + ' · Главный коридор' : '')
          }} required><option value="">{free.length ? "Выберите робота" : "Нет свободных роботов"}</option>{free.map(r => <option key={r.id} value={r.id}>{r.name} ({r.id}) · этаж {r.floor}</option>)}</select></label>
          <label>Зона / маршрут<input maxLength={255} value={zone} onChange={e => setZone(e.target.value)} required /></label>
        </div>
        <div className="form-actions">
          <button type="button" className="secondary-button" onClick={() => setShowForm(false)}>Отмена</button>
          <button className="primary-button" type="submit" disabled={saving || !selectedRobotId || !title.trim() || !zone.trim()}><Plus size={16} /> Создать задачу</button>
        </div>
      </form>}
      <div className="filter-toolbar">
        <div className="filter-pills">{['Все', 'Ожидает', 'В работе', 'Требует внимания', 'Завершена', 'Отменена'].map(s => <button key={s} className={filter === s ? 'selected' : ''} onClick={() => setFilter(s)}>{s}</button>)}</div>
        <span className="result-count">{shown.length} задач</span>
      </div>
      {current && <TaskSteps key={current.id} task={current} busy={saving} allowed={canManage(role, current, owned)} confirmLoad={t => changeStatus(t, 'load')} />}
      <div className="panel table-panel">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ЗАДАЧА</th>
                <th>РОБОТ</th>
                <th>ЗОНА</th>
                <th>СТАТУС</th>
                <th>ВРЕМЯ</th>
                <th>ДЕЙСТВИЯ</th>
              </tr>
            </thead>
            <tbody>{shown.map(t => <tr key={t.id}>
                <td>
                  <button className="task-link" aria-expanded={expanded === t.id} onClick={() => setExpanded(expanded === t.id ? null : t.id)}>{t.title} {expanded === t.id ? '▴' : '▾'}</button>
                  {t.priority === 'Высокий' && <Badge tone="red">Высокий</Badge>}
                  <small>{t.id} · {t.kind}</small>
                </td>
                <td>
                  <span className="table-robot">
                    <Bot size={15} />
                    {t.robotId}
                  </span>
                </td>
                <td>{t.zone}</td>
                <td>
                  <Badge tone={taskClass[t.status] || 'gray'} dot>{t.status}</Badge>
                </td>
                <td>{t.time}</td>
                <td>
                  {role === admin ? <select disabled={saving || ['Отменена', 'Завершена'].includes(t.status)} className="status-select"  value={t.status} onChange={e => changeStatus(t, e.target.value)} aria-label={`Статус ${t.id}`}>
                    <option>Ожидает</option>
                    <option>В работе</option>
                    <option>Требует внимания</option>
                    <option>Завершена</option>
                    <option>Отменена</option>
                  </select> : canManage(role, t, owned) ? <button className="secondary-button" disabled={saving} onClick={() => changeStatus(t, 'Отменена')}>Отменить</button> : '—'}
                </td>
              </tr>)}</tbody>
          </table>
        </div>
        {shown.length === 0 && <EmptyState title="Задач пока нет" text="Создайте новую задачу или выберите другой фильтр." />}
      </div>
    </>;
}
