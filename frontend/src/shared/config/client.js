import { API_BASE_URL } from './api.js'

export async function request(path, options = {}) {
  const token = localStorage.getItem('token')
  const login = path === '/api/login'
  const headers = new Headers(options.headers)
  if (!login) {
    if (!token) throw new Error('Войдите в систему')
    headers.set('Authorization', 'Bearer ' + token)
  }
  const response = await fetch(API_BASE_URL + path, { ...options, headers })
  if (!login && localStorage.getItem('token') !== token) throw new Error('Сеанс изменился')
  if (!login && response.status === 401) window.dispatchEvent(new Event('rms-expired'))
  if (!response.ok) {
    if (login && response.status === 401) throw new Error('Неверный логин или пароль')
    const body = await response.json().catch(() => null)
    if (typeof body?.detail === 'string') throw new Error(body.detail)
    throw new Error(response.status === 422 ? 'Проверьте заполнение полей' : 'Ошибка сервера ' + response.status)
  }
  return response
}
