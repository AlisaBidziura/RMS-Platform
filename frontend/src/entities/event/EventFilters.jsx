export function EventFilters({ query, setQuery, tone, setTone, status, retry }) {
  return <div className="command-row event-controls">
    <input type="search" aria-label="Поиск событий" placeholder="Поиск событий" value={query} onChange={e => setQuery(e.target.value)} />
    <select aria-label="Тип события" value={tone} onChange={e => setTone(e.target.value)}>
      <option value="">Все события</option><option value="warning">Внимание</option>
      <option value="success">Успешные</option><option value="info">Информация</option>
    </select>
    <button className="secondary-button" onClick={retry}>Обновить</button>
    {status === 'error' && <span role="alert">Связь потеряна. Данные могут устареть.</span>}
  </div>
}
