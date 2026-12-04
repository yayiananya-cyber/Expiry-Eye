import { STATUS_META, daysText } from '../services/constants'

export default function ExpiryBadge({ item, showDays = true }) {
  const meta = STATUS_META[item.expiry_key] || STATUS_META.no_date
  return (
    <span className="badge" style={{ color: meta.color, background: meta.tint }}>
      <span className="badge-dot" style={{ background: meta.color }} />
      {meta.label}
      {showDays && item.days_left !== null && item.days_left !== undefined && (
        <span className="badge-days"> · {daysText(item.days_left)}</span>
      )}
    </span>
  )
}
