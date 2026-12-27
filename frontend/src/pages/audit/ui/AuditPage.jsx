import { EventFilters } from '../../../entities/event/EventFilters.jsx'
import { FileText } from 'lucide-react'
import { useFilteredEvents } from '../../../entities/event/useEvents.js'
import { Badge, PageHeading } from '../../../shared/ui/index.js'

export function AuditPage() {
  const result = useFilteredEvents()
  return <>
      <PageHeading eyebrow="КОНТРОЛЬ И ПРОЗРАЧНОСТЬ" title="Журнал действий" description="Последние события и операции на сервере." action={<button className="secondary-button" onClick={() => window.print()}><FileText size={16} /> Экспорт / печать</button>} />
      <EventFilters {...result.controls} />
      <div className="panel table-panel">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ВРЕМЯ</th>
                <th>СОБЫТИЕ</th>
                <th>ДЕТАЛИ</th>
                <th>ТИП</th>
                <th>ID</th>
              </tr>
            </thead>
            <tbody>
              {result.events.length === 0 && <tr><td colSpan={5} role="status">
                {result.status === 'loading' ? 'Загрузка журнала…' : result.status === 'error' ? 'Не удалось загрузить журнал.' : 'Событий пока нет.'}
              </td></tr>}
              {result.events.map(r => <tr key={r.id}>
                <td>{r.time}</td>
                <td>
                  <b>{r.title}</b>
                </td>
                <td>{r.detail}</td>
                <td>
                  <Badge tone={r.tone === 'warning' ? 'red' : r.tone === 'success' ? 'green' : 'gray'}>{r.tone === 'warning' ? 'Внимание' : r.tone === 'success' ? 'Успешно' : 'Информация'}</Badge>
                </td>
                <td>{r.id}</td>
              </tr>)}</tbody>
          </table>
        </div>
      </div>
    </>;
}
