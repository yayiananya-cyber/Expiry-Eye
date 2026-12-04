import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BarChart3, Info } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { useInventory } from '../services/InventoryContext'
import EmptyState from '../components/EmptyState'

export default function Waste() {
  const { all } = useInventory()           // re-fetch analytics whenever the inventory changes
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.analytics().then(setData).catch((e) => setError(e.message)) }, [all])

  if (error) return <div className="callout callout-error">{error}</div>
  if (!data) return <p className="muted">Loading…</p>
  const w = data.waste
  const resolved = w.consumed + w.discarded
  if (resolved === 0) {
    return (<><h1>Waste Tracker</h1>
      <EmptyState icon={BarChart3} title="No activity yet" text="Mark items as consumed or discarded in your pantry and your habits will show up here.">
        <Link className="btn btn-primary" to="/pantry">Go to pantry</Link></EmptyState></>)
  }
  const tiles = [
    { label: 'Marked consumed', value: w.consumed },
    { label: 'Consumed on or before labelled date', value: w.consumed_before_labelled_date },
    { label: 'Marked discarded', value: w.discarded },
    { label: 'Discarded share of all marked items', value: w.discarded_share === null ? '–' : `${w.discarded_share}%` },
  ]
  return (
    <>
      <div className="page-head"><div><h1>Waste Tracker</h1>
        <p className="muted">A simple record of what you marked as consumed or discarded.</p></div></div>
      <section className="stat-row stat-row-4">
        {tiles.map((t) => <div key={t.label} className="stat"><span className="stat-value">{t.value}</span><span className="stat-label">{t.label}</span></div>)}
      </section>

      <section className="card">
        <div className="card-head"><h2>Weekly activity</h2><span className="muted small">Last 8 weeks, by week starting Monday</span></div>
        <div className="chart-box" style={{ height: 280 }}>
          <ResponsiveContainer>
            <BarChart data={data.weekly_trend}>
              <CartesianGrid vertical={false} stroke="#e8e4da" />
              <XAxis dataKey="label" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
              <Bar dataKey="consumed" name="Consumed" stackId="a" fill="#1f9d55" />
              <Bar dataKey="discarded" name="Discarded" stackId="a" fill="#8a2d3b" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="card">
        <div className="card-head"><h2>Activity by category</h2></div>
        <div className="chart-box" style={{ height: 300 }}>
          <ResponsiveContainer>
            <BarChart data={data.by_category} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid horizontal={false} stroke="#e8e4da" />
              <XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="category" width={130} tick={{ fontSize: 12 }} />
              <Tooltip /><Legend />
              <Bar dataKey="consumed" name="Consumed" fill="#1f9d55" />
              <Bar dataKey="discarded" name="Discarded" fill="#8a2d3b" />
              <Bar dataKey="active" name="Still in pantry" fill="#c9d3c4" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="callout callout-info"><Info size={18} />
        <div><strong>What these numbers mean</strong>
          <ul className="plain">{data.notes.map((n) => <li key={n}>{n}</li>)}
            {w.consumed_after_labelled_date > 0 && <li>{w.consumed_after_labelled_date} item(s) were marked consumed after their labelled date.</li>}
            {w.consumed_without_date > 0 && <li>{w.consumed_without_date} consumed item(s) had no labelled date.</li>}</ul></div>
      </section>
    </>
  )
}
