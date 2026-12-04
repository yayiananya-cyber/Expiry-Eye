import { useState } from 'react'
import { Info, Refrigerator, Snowflake, Package, Thermometer } from 'lucide-react'
import { useInventory } from '../services/InventoryContext'
import { STORAGE_GUIDE, STORAGE_OPTIONS } from '../services/constants'
import ExpiryBadge from '../components/ExpiryBadge'
import { useToast } from '../components/Toast'

const ICONS = { Refrigerated: Refrigerator, Frozen: Snowflake, Pantry: Package, 'Room temperature': Thermometer }

export default function Storage() {
  const { items, update, categories } = useInventory()
  const toast = useToast()
  const [cat, setCat] = useState(categories[0])
  const [loc, setLoc] = useState('Refrigerated')

  const move = async (item, storage) => {
    try { await update(item.id, { storage }); toast(`${item.name} moved to ${storage}`) } catch (e) { toast(e.message, 'error') }
  }
  return (
    <>
      <div className="page-head"><div><h1>Storage Assistant</h1>
        <p className="muted">Short, general storage notes and a place to record where each item lives.</p></div></div>

      <div className="callout callout-info"><Info size={18} /> General guidance only. The storage and "use within" instructions printed on the package always come first.</div>

      <div className="grid-2">
        <section className="card">
          <h2>Guidance by category</h2>
          <div className="chips">{categories.map((c) => <button key={c} className={`chip ${c === cat ? 'chip-on' : ''}`} onClick={() => setCat(c)}>{c}</button>)}</div>
          <p className="guide-text">{STORAGE_GUIDE.categories[cat]}</p>
          <h3>Good habits</h3>
          <ul className="plain">{STORAGE_GUIDE.general.map((g) => <li key={g}>{g}</li>)}</ul>
        </section>

        <section className="card">
          <h2>Guidance by location</h2>
          <div className="loc-grid">
            {STORAGE_OPTIONS.map((s) => { const I = ICONS[s]; return (
              <button key={s} className={`loc ${s === loc ? 'loc-on' : ''}`} onClick={() => setLoc(s)}><I size={22} />{s}
                <small>{items.filter((i) => i.storage === s).length} items</small></button>) })}
          </div>
          <p className="guide-text">{STORAGE_GUIDE.locations[loc]}</p>
        </section>
      </div>

      <section className="card">
        <h2>Where is everything stored?</h2>
        {items.length === 0 ? <p className="muted">Add items to your pantry to organise them by location.</p> : (
          <ul className="radar-list">
            {items.map((i) => (
              <li key={i.id}>
                <div><strong>{i.name}</strong><p className="muted small">{i.category}</p></div>
                <ExpiryBadge item={i} showDays={false} />
                <select aria-label={`Storage location for ${i.name}`} value={i.storage} onChange={(e) => move(i, e.target.value)}>
                  {STORAGE_OPTIONS.map((s) => <option key={s}>{s}</option>)}
                </select>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  )
}
