import { useEffect, useState } from 'react'
import { usePoll } from '../../shared/config/usePoll.js'
import { EventsContext } from '../../entities/event/useEvents.js'
import { Sidebar } from './Sidebar.jsx'
import { Header } from './Header.jsx'
import { Footer } from './Footer.jsx'
import { Toast } from './Toast.jsx'

export function AppLayout({ userName, role, onLogout, pathname, onOpenNotifications, toast, children }) {
  const { data: events, status, retry } = usePoll('/api/events', 6000)
  const key = 'rms-seen-' + userName
  const [seen, setSeen] = useState(() => Number(localStorage.getItem(key)))
  const newest = events[0]?.id
  useEffect(() => {
    if (newest && pathname === '/notifications') {
      localStorage.setItem(key, String(newest))
    }
  }, [newest, pathname, key])
  const unread = pathname === '/notifications' ? 0 : events.filter(e => e.id > Math.max(seen, Number(localStorage.getItem(key)))).length
  function openNotifications() {
    setSeen(newest || 0)
    onOpenNotifications()
  }
  return (
    <div className="app-shell">
      <Sidebar unread={unread} userName={userName} role={role} onLogout={onLogout} />
      <main className="main-area">
        <Header userName={userName} role={role} onLogout={onLogout} pathname={pathname} unread={unread} onOpenNotifications={openNotifications} />
        <div className="page-content"><EventsContext.Provider value={{ events, status, retry }}>{children}</EventsContext.Provider></div>
        <Footer />
      </main>
      <Toast message={toast} />
    </div>
  )
}
