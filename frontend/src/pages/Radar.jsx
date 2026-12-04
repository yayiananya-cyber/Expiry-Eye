import { Check, Radar as RadarIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useInventory } from '../services/InventoryContext'
import { useToast } from '../components/Toast'
import AlertsPanel from '../components/AlertsPanel'
import ExpiryBadge from '../components/ExpiryBadge'
import EmptyState from '../components/EmptyState'
import { DATE_TYPE_LABEL, REMINDER_DISCLAIMER, STATUS_META, STATUS_ORDER, formatDate } from '../services/constants'

const RULES = {
  date_passed: 'Labelled date is before today',
  urgent: '0 to 2 days remain',
  expiring_soon: '3 to 5 days remain',
  fresh: 'More than 5 days remain',
  no_date: 'No labelled date entered',
}

export default function Radar() {
  const { items, update } = useInventory()
  const toast = useToast()
  const done = async (i, status) => {
    try { await update(i.id, { status }); toast(`${i.name} marked ${status}`) } catch (e) { toast(e.message, 'error') }
  }
  if (!items.length) {
    return (<><h1>Expiry Radar</h1>
      <EmptyState icon={RadarIcon} title="Nothing to watch yet" text="Add pantry items with a labelled date and they will be grouped here.">
        <Link className="btn btn-primary" to="/pantry?add=1">Add an item</Link></EmptyState></>)
  }
  return (
    <>
      <div className="page-head"><div><h1>Expiry Radar</h1>
        <p className="muted">Groups are recalculated from each labelled date every time this page loads.</p></div></div>

      <section className="card">
        <div className="card-head"><h2>Reminders</h2></div>
        <AlertsPanel />
      </section>

      {STATUS_ORDER.map((key) => {
        const list = items.filter((i) => i.expiry_key === key)
        if (!list.length) return null
        const meta = STATUS_META[key]
        return (
          <section key={key} className="card radar-group" style={{ '--group': meta.color }}>
            <div className="card-head">
              <h2><span className="dot" style={{ background: meta.color }} /> {meta.label} <span className="count">{list.length}</span></h2>
              <span className="muted small">{RULES[key]}</span>
            </div>
            <ul className="radar-list">
              {list.map((i) => (
                <li key={i.id}>
                  <div>
                    <strong>{i.name}</strong>
                    <p className="muted small">{i.quantity} {i.unit} · {i.storage} · {DATE_TYPE_LABEL[i.date_type]}: {formatDate(i.labelled_date)}</p>
                  </div>
                  <ExpiryBadge item={i} />
                  <div className="row">
                    <button className="btn btn-soft btn-sm" onClick={() => done(i, 'consumed')}><Check size={15} /> Consumed</button>
                    <button className="btn btn-ghost btn-sm" onClick={() => done(i, 'discarded')}>Discarded</button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )
      })}
      <p className="small muted note">{REMINDER_DISCLAIMER} A "best before" date is about quality; a "use by" date is about safety.
        Never assume food is safe just because its printed date has not passed.</p>
    </>
  )
}
