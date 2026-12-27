import { EventFilters } from '../../../entities/event/EventFilters.jsx'
import { Bell } from 'lucide-react'
import { useFilteredEvents } from '../../../entities/event/useEvents.js'
import { Badge, PageHeading } from '../../../shared/ui/index.js'

export function NotificationsPage() {
  const { status, events, controls } = useFilteredEvents()
  return <>
      <PageHeading eyebrow="ЦЕНТР СОБЫТИЙ" title="Уведомления" description="События, требующие внимания оператора." />
      <EventFilters {...controls} />
      <div className="panel">
        <div className="events-list notification-list">{!events.length && <p role="status">{status === 'loading' ? 'Загрузка событий…' : status === 'error' ? 'Не удалось загрузить события' : 'Событий пока нет'}</p>}
          {events.map(e => <div className="event-row" key={e.id}>
            <div className={`event-mark ${e.tone}`}>
              <Bell size={15} />
            </div>
            <div className="event-text">
              <b>{e.title}</b>
              <small>{e.detail}</small>
            </div>
            <time>{e.time}</time>
            <Badge tone={e.tone === 'warning' ? 'red' : 'gray'}>{e.tone === 'warning' ? 'Требует внимания' : 'Событие'}</Badge>
          </div>)}</div>
      </div>
    </>;
}
