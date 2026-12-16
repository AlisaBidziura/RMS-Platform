import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { request } from '../shared/config/client.js'
import { WS_URL } from '../shared/config/api.js'
import { AppRouter } from './router/AppRouter.jsx'

function App() {
  const [loggedIn, setLoggedIn] = useState(() => localStorage.getItem('token')?.split('.').length === 3)
  const [role, setRole] = useState(() => localStorage.getItem('rms-demo-role') || 'Диспетчер')
  const [robots, setRobots] = useState([])
  const [live, setLive] = useState('')
  const [owned, setOwned] = useState(() => {
    try {
      const record = JSON.parse(sessionStorage.getItem('rms-owned'))
      return record?.user === localStorage.getItem('rms-demo-user') && Array.isArray(record.ids) ? record.ids : []
    } catch { return [] }
  })
  function remember(id) {
    const next = [...owned, id]
    setOwned(next)
    sessionStorage.setItem('rms-owned', JSON.stringify({ user: localStorage.getItem('rms-demo-user'), ids: next }))
  }
  const [tasks, setTasks] = useState([])

  useEffect(() => {
    if (!loggedIn) return
    const controller = new AbortController()
    const { signal } = controller
    window.addEventListener('rms-expired', logout, { signal })
    let receivedUpdate = false
    let fallback
    async function load(path, update) {
      try {
        const response = await request(path, { signal })
        const list = await response.json()
        if (!Array.isArray(list)) throw new Error()
        if (!signal.aborted && !receivedUpdate) update(list)
      } catch {
        if (!signal.aborted) setToast('Не удалось загрузить данные')
      }
    }
    function refresh() {
      load('/api/robots', list => setRobots(previous => {
        const last = new Map(previous.map(r => [r.id, r]))
        return list.map(r => {
          const old = last.get(r.id)
          return old?.floor === r.floor ? { ...r, x: old.x, y: old.y } : r
        })
      }))
      load('/api/tasks', setTasks)
    }
    refresh()

    let socket
    let timer
    let stale
    function watch() {
      clearTimeout(stale)
      stale = setTimeout(() => {
        if (!signal.aborted) {
          setLive('Нет свежих данных. Показаны последние известные значения.')
          socket.close()
        }
      }, 10000)
    }
    function connect() {
      socket = new WebSocket(WS_URL)
      watch()
      socket.onclose = () => {
        if (signal.aborted) return
        clearTimeout(stale)
        receivedUpdate = false
        if (!fallback) fallback = setInterval(refresh, 6000)
        setLive('Нет связи с WebSocket. Координаты могут устареть. Повторяем подключение…')
        timer = setTimeout(connect, 3000)
      }
      socket.onmessage = event => {
        if (signal.aborted) return
        try {
          const data = JSON.parse(event.data)
          if (data?.type !== 'update' || !Array.isArray(data.robots) || !Array.isArray(data.tasks)) return
          watch()
          setLive('')
          clearInterval(fallback)
          fallback = undefined
          receivedUpdate = true
          setRobots(data.robots)
          setTasks(data.tasks)
        } catch {
          setToast('Некорректное сообщение сервера')
        }
      }
    }
    connect()
    return () => {
      controller.abort()
      clearInterval(fallback)
      clearTimeout(timer)
      clearTimeout(stale)
      socket.close()
    }
  }, [loggedIn]);

  const [query, setQuery] = useState('')
  const [floor, setFloor] = useState('2')
  const [toast, setToast] = useState('')
  const navigate = useNavigate()
  useEffect(() => { if (toast) { const t = setTimeout(() => setToast(''), 2600); return () => clearTimeout(t) } }, [toast])
  const notify = (s) => setToast(s)
  function logout() {
    for (const key of ['token', 'rms-demo-login', 'rms-demo-user', 'rms-demo-role']) localStorage.removeItem(key)
    setQuery('')
    setFloor('2')
    setToast('')
    setOwned([])
    sessionStorage.removeItem('rms-owned')
    setLive('')
    setLoggedIn(false)
    setRobots([])
    setTasks([])
  }

  useEffect(() => {
    function syncSession(event) {
      if (event.key === 'token' || event.key === null) window.location.reload()
    }
    window.addEventListener('storage', syncSession)
    return () => window.removeEventListener('storage', syncSession)
  }, [])

  const login = async (name, password) => {
    const res = await request('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ login: name, password })
    })
    const { token, user, role } = await res.json()
    if (typeof token !== 'string' || token.split('.').length !== 3 || !user || !role) throw new Error('Некорректный ответ сервера')
    localStorage.setItem('token', token)
    localStorage.setItem('rms-demo-user', user)
    localStorage.setItem('rms-demo-role', role)
    setOwned([])
    sessionStorage.removeItem('rms-owned')
    setRole(role)
    setLoggedIn(true)
    navigate('/dashboard')
  }

  return (
    <AppRouter
      live={live} owned={owned} remember={remember}
      loggedIn={loggedIn}
      userName={localStorage.getItem('rms-demo-user') || 'Демо пользователь'}
      role={role}
      onLogin={login}
      onLogout={logout}
      robots={robots}
      tasks={tasks}
      setTasks={setTasks}
      query={query}
      setQuery={setQuery}
      floor={floor}
      setFloor={setFloor}
      notify={notify}
      toast={toast}
    />
  )
}

export default App
