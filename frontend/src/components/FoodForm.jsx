import { useState } from 'react'
import { DATE_TYPE_HELP, DATE_TYPE_LABEL, STORAGE_OPTIONS, todayISO } from '../services/constants'
import { useInventory } from '../services/InventoryContext'

export const emptyFood = () => ({
  name: '', category: 'Other', quantity: 1, unit: 'item', purchase_date: todayISO(),
  labelled_date: '', date_type: 'best_before', storage: 'Refrigerated',
})

// Used for manual add, edit, and the OCR review step. Never saves by itself.
export default function FoodForm({ initial, onSubmit, onCancel, submitLabel = 'Save item', busy, errors = {}, values, onChange }) {
  const { categories } = useInventory()
  const [local, setLocal] = useState({ ...emptyFood(), ...initial })
  // Controlled by a parent (the scan review step) when `values` is supplied.
  const f = values || local
  const setAll = onChange || setLocal
  const set = (k) => (e) => setAll({ ...f, [k]: e.target.value })
  const err = (k) => errors[k] && <span className="field-error">{errors[k]}</span>

  return (
    <form className="form" onSubmit={(e) => { e.preventDefault(); onSubmit({ ...f, quantity: Number(f.quantity) }) }} noValidate>
      <label className="field span-2">
        <span>Product name</span>
        <input value={f.name} onChange={set('name')} placeholder="e.g. Whole milk" maxLength={80} autoFocus />
        {err('name')}
      </label>
      <label className="field">
        <span>Category</span>
        <select value={f.category} onChange={set('category')}>{categories.map((c) => <option key={c}>{c}</option>)}</select>
        {err('category')}
      </label>
      <label className="field">
        <span>Storage</span>
        <select value={f.storage} onChange={set('storage')}>{STORAGE_OPTIONS.map((s) => <option key={s}>{s}</option>)}</select>
        {err('storage')}
      </label>
      <label className="field">
        <span>Quantity</span>
        <input type="number" min="0" step="any" value={f.quantity} onChange={set('quantity')} />
        {err('quantity')}
      </label>
      <label className="field">
        <span>Unit</span>
        <input value={f.unit} onChange={set('unit')} placeholder="litre, kg, pack…" maxLength={20} />
        {err('unit')}
      </label>
      <label className="field">
        <span>Date type</span>
        <select value={f.date_type} onChange={set('date_type')}>
          {Object.entries(DATE_TYPE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        {err('date_type')}
      </label>
      <label className="field">
        <span>Labelled date</span>
        <input type="date" value={f.labelled_date || ''} onChange={set('labelled_date')} />
        {err('labelled_date')}
      </label>
      <p className="hint span-2">{DATE_TYPE_HELP[f.date_type]} Leave the date empty if the package has none.</p>
      <label className="field span-2">
        <span>Purchase date (optional)</span>
        <input type="date" value={f.purchase_date || ''} onChange={set('purchase_date')} />
        {err('purchase_date')}
      </label>
      <div className="form-actions span-2">
        {onCancel && <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>}
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : submitLabel}</button>
      </div>
    </form>
  )
}
