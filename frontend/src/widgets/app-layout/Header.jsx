import { Bell, LogOut } from 'lucide-react'
import { getPageTitle } from './navigation.js'

export function Header({ unread, pathname, onOpenNotifications, userName, role, onLogout }) {
  return (
    <header className="topbar">
      <div className="breadcrumbs">
        <span>RMS Platform</span>
        <span className="crumb-slash">/</span>
        <b>{getPageTitle(pathname)}</b>
      </div>
      <div className="top-actions">
        <button className="icon-button notification-button" aria-label="Уведомления" onClick={onOpenNotifications}>
          <Bell size={18} />{unread > 0 && <span className="event-count">{unread}</span>}
        </button>
        <details className="header-profile" onBlur={event => {
          if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false
        }} onKeyDown={event => {
          if (event.key === 'Escape') {
            event.currentTarget.open = false
            event.currentTarget.querySelector('summary').focus()
          }
        }}>
          <summary className="top-avatar" aria-label="Профиль">{userName.slice(0, 2).toUpperCase()}</summary>
          <div className="header-profile-panel">
            <b>{userName}</b>
            <small>{role}</small>
            <button type="button" className="secondary-button" onClick={onLogout}><LogOut size={16} /> Выйти</button>
          </div>
        </details>
      </div>
    </header>
  )
}
