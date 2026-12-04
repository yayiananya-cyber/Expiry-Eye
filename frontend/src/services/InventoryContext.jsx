import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from './api'
import { useAuth } from './AuthContext'
import { FALLBACK_CATEGORIES } from './constants'

const Ctx = createContext(null)
export const useInventory = () => useContext(Ctx)

// Single source of truth for pantry items, alerts and server info.
// Statuses are recalculated by the server on every request, so a refresh always shows today's view.
export function InventoryProvider({ children }) {
  const { user, ready, authEnabled } = useAuth()
  const [all, setAll] = useState([])
  const [alerts, setAlerts] = useState([])
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    try {
      const [food, al] = await Promise.all([api.listFood('all'), api.alerts()])
      setAll(food.items)
      setAlerts(al.alerts)
      setError('')
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!ready || (authEnabled && !user)) return
    api.health().then(setHealth).catch(() => {})
    refresh()
    const onFocus = () => refresh()           // recalculate when the tab becomes active again
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [ready, user, authEnabled, refresh])

  const actions = useMemo(() => ({
    async add(item) { const r = await api.createFood(item); await refresh(); return r.item },
    async update(id, fields) { const r = await api.updateFood(id, fields); await refresh(); return r.item },
    async remove(id) { await api.deleteFood(id); await refresh() },
    async dismiss(key) { await api.dismissAlert(key); await refresh() },
  }), [refresh])

  const value = {
    all,
    items: all.filter((i) => i.status === 'active'),
    alerts, health, loading, error, refresh, ...actions,
    categories: health?.options?.categories || FALLBACK_CATEGORIES,
  }
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
