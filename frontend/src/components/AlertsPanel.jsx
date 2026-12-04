import { Bell, Check, X } from 'lucide-react'
import { useInventory } from '../services/InventoryContext'
import { useToast } from './Toast'
import { formatDate } from '../services/constants'

export default function AlertsPanel({ limit }) {
  const { alerts, dismiss, update } = useInventory()
  const toast = useToast()
  const shown = limit ? alerts.slice(0, limit) : alerts

  const run = async (fn, msg) => {
    try { await fn(); toast(msg) } catch (e) { toast(e.message, 'error') }
  }

  if (!alerts.length) {
    return <p className="muted"><Bell size={16} className="inline-icon" /> No reminders right now. We flag items two days before and on their labelled date.</p>
  }
  return (
    <ul className="alert-list">
      {shown.map((a) => (
        <li key={a.key} className={`alert alert-${a.severity}`}>
          <div>
            <strong>{a.name}</strong>
            <p>{a.message} <span className="muted">({formatDate(a.labelled_date)})</span></p>
          </div>
          <div className="alert-actions">
            <button className="btn btn-soft btn-sm" onClick={() => run(() => update(a.item_id, { status: 'consumed' }), `${a.name} marked consumed`)}>
              <Check size={15} /> Consumed
            </button>
            <button className="icon-btn" aria-label={`Dismiss reminder for ${a.name}`} onClick={() => run(() => dismiss(a.key), 'Reminder dismissed')}>
              <X size={16} />
            </button>
          </div>
        </li>
      ))}
      {limit && alerts.length > limit && <li className="muted small">+ {alerts.length - limit} more on the Expiry Radar page</li>}
    </ul>
  )
}
