import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { request } from '../shared/config/client.js'
import { WS_URL } from '../shared/config/api.js'
import { AppRouter } from './router/AppRouter.jsx'

function App() {
  const [loggedIn, setLoggedIn] = useState(() => localStorage.getItem('token')?.split('.').length === 3)
  const [role, setRole] = useState(() => localStorage.getItem('rms-demo-role') || 'Диспетчер')
  const [robots, setRobots] = useState([])
  const [tasks, setTasks] = useState([])

  useEffect(() => {
    if (!loggedIn) return
    const controller = new AbortController()
    const { signal } = controller
    window.addEventListener('rms-expired', logout, { signal })
    let receivedUpdate = false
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
    load('/api/robots', setRobots)
    load('/api/tasks', setTasks)

    let socket
    let timer
    function connect() {
      socket = new WebSocket(WS_URL)
      socket.onclose = () => {
        if (signal.aborted) return
        setToast('Связь прервана. Переподключение…')
        timer = setTimeout(connect, 3000)
      }
      socket.onmessage = event => {
        if (signal.aborted) return
        try {
          const data = JSON.parse(event.data)
          if (data?.type !== 'update' || !Array.isArray(data.robots) || !Array.isArray(data.tasks)) return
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
      clearTimeout(timer)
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
    setRole(role)
    setLoggedIn(true)
    navigate('/dashboard')
  }

  return (
    <AppRouter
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
