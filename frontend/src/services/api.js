// Thin fetch wrapper for the Flask API. No secrets live here.
import { getIdToken } from './firebase'

const BASE = import.meta.env.VITE_API_URL || ''

export class ApiError extends Error {
  constructor(message, status, fields) {
    super(message)
    this.status = status
    this.fields = fields || {}
  }
}

async function request(path, { method = 'GET', body, form } = {}) {
  const headers = {}
  const token = await getIdToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body) headers['Content-Type'] = 'application/json'
  let res
  try {
    res = await fetch(`${BASE}${path}`, {
      method, headers, body: form || (body ? JSON.stringify(body) : undefined),
    })
  } catch {
    throw new ApiError('Cannot reach the ExpiryEye server. Check that the backend is running.', 0)
  }
  let data = {}
  try { data = await res.json() } catch { /* non-JSON error body */ }
  if (!res.ok) throw new ApiError(data.error || `Request failed (${res.status})`, res.status, data.fields)
  return data
}

export const api = {
  health: () => request('/api/health'),
  listFood: (status = 'all') => request(`/api/food?status=${status}`),
  createFood: (item) => request('/api/food', { method: 'POST', body: item }),
  updateFood: (id, fields) => request(`/api/food/${id}`, { method: 'PUT', body: fields }),
  deleteFood: (id) => request(`/api/food/${id}`, { method: 'DELETE' }),
  scan: (file) => {
    const form = new FormData()
    form.append('image', file)
    return request('/api/scan', { method: 'POST', form })
  },
  alerts: () => request('/api/alerts'),
  dismissAlert: (key) => request('/api/alerts/dismiss', { method: 'POST', body: { key } }),
  recipes: (payload) => request('/api/recipes', { method: 'POST', body: payload }),
  analytics: () => request('/api/analytics'),
  seedDemo: () => request('/api/demo/seed', { method: 'POST' }),
  clearDemo: () => request('/api/demo/seed', { method: 'DELETE' }),
}
