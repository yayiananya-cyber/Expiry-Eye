import { useState } from 'react'
import { ChefHat, Clock, ShoppingBasket, RefreshCw, Loader2, AlertTriangle, ShieldAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { useInventory } from '../services/InventoryContext'
import ExpiryBadge from '../components/ExpiryBadge'
import EmptyState from '../components/EmptyState'

export default function Recipes() {
  const { items, health } = useInventory()
  const [selected, setSelected] = useState([])
  const [diet, setDiet] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [out, setOut] = useState(null)

  const usable = items.filter((i) => i.expiry_key !== 'date_passed')
  const blocked = items.filter((i) => i.expiry_key === 'date_passed')
  const toggle = (list, setList, v) => setList(list.includes(v) ? list.filter((x) => x !== v) : [...list, v])
  const prioritise = () => setSelected(usable.filter((i) => ['urgent', 'expiring_soon'].includes(i.expiry_key)).map((i) => i.id))

  const generate = async () => {
    setBusy(true); setError('')
    try { setOut(await api.recipes({ item_ids: selected, dietary: diet, count: 3 })) }
    catch (e) { setError(e.message); setOut(null) }
    finally { setBusy(false) }
  }

  if (!items.length) {
    return (<><h1>Recipe Rescue</h1>
      <EmptyState icon={ChefHat} title="Add ingredients first" text="Recipe ideas are built from items in your pantry.">
        <Link className="btn btn-primary" to="/pantry?add=1">Add an item</Link></EmptyState></>)
  }

  return (
    <>
      <div className="page-head"><div><h1>Recipe Rescue</h1>
        <p className="muted">Pick ingredients and Gemini suggests a few simple recipes. Items with the nearest labelled dates are prioritised.</p></div></div>

      {health && !health.gemini_configured && (
        <div className="callout callout-warn"><AlertTriangle size={18} /> Gemini is not configured on the server yet. Add GEMINI_API_KEY to backend/.env and restart the backend to enable recipes.</div>
      )}

      <div className="recipe-grid">
        <section className="card">
          <div className="card-head"><h2>Ingredients</h2>
            <button className="btn btn-ghost btn-sm" onClick={prioritise}>Select items to use soon</button></div>
          <ul className="pick-list">
            {usable.map((i) => (
              <li key={i.id}>
                <label className={`pick ${selected.includes(i.id) ? 'pick-on' : ''}`}>
                  <input type="checkbox" checked={selected.includes(i.id)} onChange={() => toggle(selected, setSelected, i.id)} />
                  <span><strong>{i.name}</strong><small>{i.quantity} {i.unit}</small></span>
                  <ExpiryBadge item={i} showDays={false} />
                </label>
              </li>
            ))}
          </ul>
          {blocked.length > 0 && (
            <p className="small muted"><ShieldAlert size={14} className="inline-icon" /> Not offered for recipes because the labelled date has passed: {blocked.map((b) => b.name).join(', ')}. Check these before using them.</p>
          )}

          <h3>Dietary preferences</h3>
          <div className="chips">
            {(health?.options?.dietary || ['Vegetarian', 'Vegan', 'Gluten-free', 'Dairy-free']).map((d) => (
              <button key={d} type="button" className={`chip ${diet.includes(d) ? 'chip-on' : ''}`} onClick={() => toggle(diet, setDiet, d)}>{d}</button>
            ))}
          </div>
          <button className="btn btn-primary wide" disabled={busy || selected.length === 0} onClick={generate}>
            {busy ? <><Loader2 size={18} className="spin" /> Asking Gemini…</> : out ? <><RefreshCw size={18} /> Regenerate ideas</> : <><ChefHat size={18} /> Suggest recipes ({selected.length})</>}
          </button>
          {selected.length === 0 && <p className="small muted">Select at least one ingredient.</p>}
        </section>

        <section>
          {error && <div className="callout callout-error" role="alert"><AlertTriangle size={18} /> {error}</div>}
          {!out && !error && <div className="card"><p className="muted">Your recipe ideas will appear here.</p></div>}
          {out && (
            <>
              <div className="callout callout-info"><ShieldAlert size={18} /> {out.safety_notice}</div>
              {out.excluded?.map((x) => <div key={x.name} className="callout callout-warn"><AlertTriangle size={18} /> {x.name}: {x.reason}</div>)}
              {out.recipes.map((r) => (
                <article key={r.name} className="card recipe">
                  <div className="card-head"><h2>{r.name}</h2>
                    {r.cooking_time_minutes && <span className="tag"><Clock size={14} /> ~{r.cooking_time_minutes} min</span>}</div>
                  <h3>From your pantry</h3>
                  <ul className="plain">{r.required_ingredients.map((x) => <li key={x}>{x}</li>)}</ul>
                  {r.additional_ingredients.length > 0 && (<>
                    <h3><ShoppingBasket size={16} className="inline-icon" /> You may need to buy</h3>
                    <ul className="plain">{r.additional_ingredients.map((x) => <li key={x}>{x}</li>)}</ul></>)}
                  <h3>Steps</h3>
                  <ol>{r.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
                </article>
              ))}
              <p className="small muted">Generated by {out.model}. AI suggestions can be wrong; check ingredients and cooking times yourself.</p>
            </>
          )}
        </section>
      </div>
    </>
  )
}
