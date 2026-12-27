import { useState } from 'react'
import { request } from '../../../shared/config/client.js'

export function ResetPanel() {
  const [value, setValue] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function reset() {
    if (busy || value !== 'СБРОС' || !window.confirm('Безвозвратно удалить все задачи и сбросить роботов для всех пользователей?')) return
    setBusy(true)
    try {
      await request('/api/admin/reset', { method: 'POST' })
      sessionStorage.removeItem('rms-owned')
      window.location.reload()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  return <details className="panel reset-box">
    <summary>Сброс системы · только для администратора</summary>
    <p>Все задачи и этапы будут удалены. Заряд, состояния и координаты роботов сбросятся для всех пользователей. Отменить это действие нельзя.</p>
    <div className="command-row event-controls">
      <label>Введите СБРОС <input autoComplete="off" value={value} onChange={e => setValue(e.target.value)} /></label>
      <button className="secondary-button" disabled={busy || value !== 'СБРОС'} onClick={reset}>Сбросить систему</button>
    </div>
    {error && <p role="alert">{error}</p>}
  </details>
}
