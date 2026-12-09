import { useEffect, useState } from 'react'
import { request } from '../../shared/config/client.js'

export function useEvents() {
  const [result, setResult] = useState({ status: 'loading', events: [] })
  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    async function load() {
      try {
        const response = await request('/api/events', { signal })
        const events = await response.json()
        if (!Array.isArray(events)) throw new Error('Некорректный ответ сервера')
        if (!signal.aborted) setResult({ status: 'ready', events })
      } catch {
        if (!signal.aborted) setResult({ status: 'error', events: [] })
      }
    }
    load()
    return () => controller.abort()
  }, [])
  return result
}
