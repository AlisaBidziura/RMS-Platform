import { useState, useEffect } from 'react'
import { request } from './client.js'

export function usePoll(path, delay) {
  const [state, setState] = useState({})
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    let timer
    async function read() {
      try {
        const response = await request(path, { signal })
        const data = await response.json()
        if (!Array.isArray(data)) throw new Error('Некорректный ответ сервера')
        if (!signal.aborted) setState({ path, data, status: 'ready' })
      } catch (error) {
        if (!signal.aborted) setState(prev => ({ path, data: prev.path === path ? prev.data : [], status: 'error', error: error.message }))
      }
      if (!signal.aborted) timer = setTimeout(read, delay)
    }
    read()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [path, delay, revision])
  return { ...(state.path === path ? state : { data: [], status: 'loading' }), retry: () => setRevision(x => x + 1) }
}
