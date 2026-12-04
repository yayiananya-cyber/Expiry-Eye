import { useState } from 'react'
import { Check, Trash2, Pencil, Snowflake, Package, Thermometer, Refrigerator } from 'lucide-react'
import ExpiryBadge from './ExpiryBadge'
import { DATE_TYPE_LABEL, formatDate } from '../services/constants'

const STORAGE_ICON = { Refrigerated: Refrigerator, Frozen: Snowflake, Pantry: Package, 'Room temperature': Thermometer }

export default function FoodCard({ item, onConsumed, onDiscarded, onEdit, onDelete }) {
  const [confirming, setConfirming] = useState(false)
  const StorageIcon = STORAGE_ICON[item.storage] || Package
  return (
    <article className={`food-card status-${item.expiry_key}`}>
      <div className="food-card-main">
        <div className="food-card-title">
          <h3>{item.name}</h3>
          {item.is_sample && <span className="tag">Sample</span>}
        </div>
        <p className="muted">{item.quantity} {item.unit} · {item.category}</p>
        <p className="food-meta"><StorageIcon size={15} /> {item.storage}</p>
        <p className="food-date">
          <strong>{DATE_TYPE_LABEL[item.date_type] || 'Labelled date'}:</strong> {formatDate(item.labelled_date)}
        </p>
        <ExpiryBadge item={item} />
      </div>
      <div className="food-card-actions">
        {confirming ? (
          <>
            <span className="muted small">Delete this item?</span>
            <button className="btn btn-danger btn-sm" onClick={() => onDelete(item)}>Delete</button>
            <button className="btn btn-ghost btn-sm" onClick={() => setConfirming(false)}>Keep</button>
          </>
        ) : (
          <>
            <button className="btn btn-soft btn-sm" onClick={() => onConsumed(item)}><Check size={15} /> Consumed</button>
            <button className="btn btn-ghost btn-sm" onClick={() => onDiscarded(item)}>Discarded</button>
            <button className="icon-btn" aria-label={`Edit ${item.name}`} onClick={() => onEdit(item)}><Pencil size={16} /></button>
            <button className="icon-btn" aria-label={`Delete ${item.name}`} onClick={() => setConfirming(true)}><Trash2 size={16} /></button>
          </>
        )}
      </div>
    </article>
  )
}
