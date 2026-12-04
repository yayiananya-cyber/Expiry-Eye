import { Link } from 'react-router-dom'
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { ScanLine, Plus, ChefHat, Package } from 'lucide-react'
import { useInventory } from '../services/InventoryContext'
import AlertsPanel from '../components/AlertsPanel'
import EmptyState from '../components/EmptyState'
import { STATUS_HEX, STATUS_META, STATUS_ORDER, REMINDER_DISCLAIMER, daysText } from '../services/constants'

const greeting = () => {
  const h = new Date().getHours()
  return h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'
}

// The next seven days, one column each, plus a column for dates that already passed.
function RadarStrip({ items }) {
  const cols = [{ label: 'Passed', test: (d) => d < 0, tone: 'date_passed' }]
  for (let d = 0; d < 7; d++) {
    cols.push({ label: d === 0 ? 'Today' : d === 1 ? 'Tomorrow' : `+${d} days`, test: (x) => x === d, tone: d <= 2 ? 'urgent' : 'expiring_soon' })
  }
  return (
    <div className="strip" role="list" aria-label="Labelled dates over the next seven days">
      {cols.map((c) => {
        const here = items.filter((i) => i.days_left !== null && c.test(i.days_left))
        return (
          <div key={c.label} className="strip-col" role="listitem">
            <div className="strip-head" style={{ borderColor: STATUS_HEX[c.tone] }}>
              <span>{c.label}</span><b>{here.length}</b>
            </div>
            <ul>
              {here.slice(0, 4).map((i) => (
                <li key={i.id} style={{ background: STATUS_META[i.expiry_key].tint, color: STATUS_META[i.expiry_key].color }}>{i.name}</li>
              ))}
              {here.length > 4 && <li className="strip-more">+{here.length - 4} more</li>}
            </ul>
          </div>
        )
      })}
    </div>
  )
}

export default function Dashboard() {
  const { items, all, loading } = useInventory()
  const counts = STATUS_ORDER.reduce((a, k) => ({ ...a, [k]: items.filter((i) => i.expiry_key === k).length }), {})
  const pie = STATUS_ORDER.filter((k) => counts[k] > 0).map((k) => ({ key: k, name: STATUS_META[k].label, value: counts[k] }))
  const catMap = {}
  items.forEach((i) => { catMap[i.category] = (catMap[i.category] || 0) + 1 })
  const bars = Object.entries(catMap).map(([category, count]) => ({ category, count })).sort((a, b) => b.count - a.count)

  const activity = [...all]
    .sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)))
    .slice(0, 6)
    .map((i) => ({
      id: i.id, name: i.name, when: i.updated_at,
      verb: i.status === 'consumed' ? 'Marked consumed' : i.status === 'discarded' ? 'Marked discarded' : i.created_at === i.updated_at ? 'Added to pantry' : 'Updated',
    }))

  const tiles = [
    { label: 'Active items', value: items.length, color: 'var(--ink)' },
    { label: 'Fresh', value: counts.fresh, color: STATUS_META.fresh.color },
    { label: 'Expiring soon', value: counts.expiring_soon, color: STATUS_META.expiring_soon.color },
    { label: 'Urgent', value: counts.urgent, color: STATUS_META.urgent.color },
    { label: 'Date passed', value: counts.date_passed, color: STATUS_META.date_passed.color },
  ]

  if (!loading && all.length === 0) {
    return (
      <>
        <h1>{greeting()}</h1>
        <EmptyState icon={Package} title="Your pantry is empty" text="Scan a food label or add your first item to start tracking labelled dates.">
          <Link className="btn btn-primary" to="/scan"><ScanLine size={18} /> Scan a label</Link>
          <Link className="btn btn-soft" to="/pantry?add=1"><Plus size={18} /> Add manually</Link>
        </EmptyState>
      </>
    )
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{greeting()}</h1>
          <p className="muted">{new Date().toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })}</p>
        </div>
        <div className="quick-actions">
          <Link className="btn btn-primary" to="/scan"><ScanLine size={18} /> Scan label</Link>
          <Link className="btn btn-soft" to="/pantry?add=1"><Plus size={18} /> Add item</Link>
          <Link className="btn btn-soft" to="/recipes"><ChefHat size={18} /> Find recipes</Link>
        </div>
      </div>

      <section className="stat-row" aria-label="Pantry summary">
        {tiles.map((t) => (
          <div key={t.label} className="stat">
            <span className="stat-value" style={{ color: t.color }}>{t.value}</span>
            <span className="stat-label">{t.label}</span>
          </div>
        ))}
      </section>

      <section className="card">
        <div className="card-head"><h2>Radar: next 7 days</h2><Link to="/radar">Open Expiry Radar</Link></div>
        <RadarStrip items={items} />
        <p className="small muted">{REMINDER_DISCLAIMER}</p>
      </section>

      <div className="grid-2">
        <section className="card">
          <div className="card-head"><h2>Reminders</h2></div>
          <AlertsPanel limit={4} />
        </section>
        <section className="card">
          <div className="card-head"><h2>Recent activity</h2></div>
          <ul className="activity">
            {activity.map((a) => (
              <li key={a.id}><span><strong>{a.name}</strong> · {a.verb}</span>
                <span className="muted small">{a.when ? new Date(a.when).toLocaleDateString(undefined, { day: 'numeric', month: 'short' }) : ''}</span></li>
            ))}
          </ul>
        </section>
      </div>

      <div className="grid-2">
        <section className="card">
          <div className="card-head"><h2>Items by reminder group</h2></div>
          <div className="chart-box" style={{ height: 240 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie data={pie} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {pie.map((p) => <Cell key={p.key} fill={STATUS_HEX[p.key]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <ul className="legend">{pie.map((p) => <li key={p.key}><i style={{ background: STATUS_HEX[p.key] }} />{p.name} ({p.value})</li>)}</ul>
        </section>
        <section className="card">
          <div className="card-head"><h2>Items by category</h2></div>
          <div className="chart-box" style={{ height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={bars} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid horizontal={false} stroke="#e8e4da" />
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="category" width={120} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Items" fill="#1f9d55" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>
    </>
  )
}
