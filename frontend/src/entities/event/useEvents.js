import { createContext, useContext } from 'react'

export const EventsContext = createContext(null)
export function useEvents() {
  return useContext(EventsContext)
}

import { useState } from 'react'
export function useFilteredEvents() {
  const { events, status, retry } = useEvents()
  const [query, setQuery] = useState('')
  const [tone, setTone] = useState('')
  const filtered = events.filter(e => (!tone || e.tone === tone) &&
    [e.title, e.detail, e.time, e.id].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
  return { events: filtered, status, controls: { query, setQuery, tone, setTone, status, retry } }
}
