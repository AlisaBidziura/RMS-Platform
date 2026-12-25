import { useEffect, useState } from 'react'
import { API_BASE_URL } from '../../../shared/config/api.js'
import { request } from '../../../shared/config/client.js'
import { loadPlan } from './serverMaps.js'

const initialResult = { status: 'loading', maps: [], error: '' }

export function useMapData() {
  const [requestId, setRequestId] = useState(0)
  const [result, setResult] = useState(initialResult)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    async function load() {
      try {
        const response = await request('/api/maps', { signal })
        const entries = await response.json()
        if (signal.aborted) return
        const maps = entries.map(({ id, name, floor }) => ({ uid: id, name, floor }))
        setResult({ status: 'ready', maps })
        // Каждый этаж становится доступен сразу после декодирования его плана.
        entries.forEach(async (entry, index) => {
          const plan = await loadPlan(entry, API_BASE_URL, signal).catch(() => ({ failed: true }))
          if (signal.aborted) return
          setResult(current => ({
            ...current,
            maps: current.maps.map((map, i) => i === index ? { ...map, ...plan } : map),
          }))
        })
      } catch {
        if (!signal.aborted) setResult({ ...initialResult, status: 'error', error: 'Не удалось получить данные карты.' })
      }
    }
    load()
    return () => controller.abort()
  }, [requestId])

  function retry() {
    setResult(initialResult)
    setRequestId(id => id + 1)
  }

  return { ...result, retry }
}
