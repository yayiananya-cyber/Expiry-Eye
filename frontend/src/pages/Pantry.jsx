import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Plus, Search, Package } from 'lucide-react'
import { useInventory } from '../services/InventoryContext'
import { useToast } from '../components/Toast'
import FoodCard from '../components/FoodCard'
import FoodForm from '../components/FoodForm'
import Modal from '../components/Modal'
import EmptyState from '../components/EmptyState'
import { STATUS_META, STATUS_ORDER, STORAGE_OPTIONS } from '../services/constants'

export default function Pantry() {
  const { items, add, update, remove, categories, loading } = useInventory()
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const [q, setQ] = useState('')
  const [cat, setCat] = useState('')
  const [status, setStatus] = useState('')
  const [storage, setStorage] = useState('')
  const [editing, setEditing] = useState(null)       // item being edited
  const [adding, setAdding] = useState(params.get('add') === '1')
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState({})

  const shown = useMemo(() => items.filter((i) =>
    (!q || i.name.toLowerCase().includes(q.toLowerCase())) &&
    (!cat || i.category === cat) && (!status || i.expiry_key === status) && (!storage || i.storage === storage)
  ), [items, q, cat, status, storage])

  const close = () => { setAdding(false); setEditing(null); setErrors({}); if (params.has('add')) setParams({}) }

  const save = async (data) => {
    setBusy(true); setErrors({})
    try {
      if (editing) { await update(editing.id, data); toast('Item updated') }
      else { await add({ ...data, source: 'manual' }); toast('Item added to your pantry') }
      close()
    } catch (e) {
      setErrors(e.fields || {})
      toast(e.message, 'error')
    } finally { setBusy(false) }
  }

  const mark = async (item, status) => {
    try { await update(item.id, { status }); toast(`${item.name} marked ${status}`) } catch (e) { toast(e.message, 'error') }
  }
  const del = async (item) => {
    try { await remove(item.id); toast(`${item.name} deleted`) } catch (e) { toast(e.message, 'error') }
  }
  const filtered = q || cat || status || storage

  return (
    <>
      <div className="page-head">
        <div><h1>Digital Pantry</h1><p className="muted">{items.length} active item{items.length === 1 ? '' : 's'} · earliest labelled dates first</p></div>
        <button className="btn btn-primary" onClick={() => setAdding(true)}><Plus size={18} /> Add item</button>
      </div>

      <div className="toolbar">
        <label className="search"><Search size={17} /><input type="search" placeholder="Search your pantry" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search items" /></label>
        <select value={cat} onChange={(e) => setCat(e.target.value)} aria-label="Filter by category">
          <option value="">All categories</option>{categories.map((c) => <option key={c}>{c}</option>)}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by reminder group">
          <option value="">All reminder groups</option>
          {STATUS_ORDER.map((k) => <option key={k} value={k}>{STATUS_META[k].label}</option>)}
        </select>
        <select value={storage} onChange={(e) => setStorage(e.target.value)} aria-label="Filter by storage">
          <option value="">All storage</option>{STORAGE_OPTIONS.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>

      {!loading && shown.length === 0 ? (
        <EmptyState icon={Package} title={filtered ? 'No items match these filters' : 'Nothing in your pantry yet'}
          text={filtered ? 'Try clearing a filter or searching for something else.' : 'Add your first grocery item to begin tracking it.'}>
          {filtered
            ? <button className="btn btn-soft" onClick={() => { setQ(''); setCat(''); setStatus(''); setStorage('') }}>Clear filters</button>
            : <button className="btn btn-primary" onClick={() => setAdding(true)}><Plus size={18} /> Add item</button>}
        </EmptyState>
      ) : (
        <div className="food-grid">
          {shown.map((i) => (
            <FoodCard key={i.id} item={i} onEdit={setEditing} onDelete={del}
              onConsumed={(x) => mark(x, 'consumed')} onDiscarded={(x) => mark(x, 'discarded')} />
          ))}
        </div>
      )}

      {(adding || editing) && (
        <Modal title={editing ? 'Edit item' : 'Add item'} onClose={close}>
          <FoodForm initial={editing || undefined} onSubmit={save} onCancel={close} busy={busy} errors={errors}
            submitLabel={editing ? 'Save changes' : 'Add to pantry'} />
        </Modal>
      )}
    </>
  )
}
