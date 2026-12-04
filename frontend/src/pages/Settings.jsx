import { useState } from 'react'
import { Database, KeyRound, ShieldCheck, Sparkles, LogOut } from 'lucide-react'
import { api } from '../services/api'
import { useInventory } from '../services/InventoryContext'
import { useAuth } from '../services/AuthContext'
import { useToast } from '../components/Toast'

export default function Settings() {
  const { health, refresh } = useInventory()
  const { user, authEnabled, signOut } = useAuth()
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  const run = async (fn, msg) => {
    setBusy(true)
    try { const r = await fn(); await refresh(); toast(msg(r)) } catch (e) { toast(e.message, 'error') } finally { setBusy(false) }
  }
  const rows = [
    { icon: Database, label: 'Storage', ok: health?.storage_backend === 'firestore', text: health?.storage_backend === 'firestore' ? 'Firebase Firestore' : 'Local development file (Firestore not configured)' },
    { icon: Sparkles, label: 'Gemini recipes', ok: health?.gemini_configured, text: health?.gemini_configured ? 'API key found on the server' : 'No API key on the server' },
    { icon: ShieldCheck, label: 'Sign-in', ok: health?.auth_required, text: health?.auth_required ? 'Required - each user sees only their own items' : 'Off - single demo user' },
    { icon: KeyRound, label: 'Date today (server)', ok: true, text: health?.today || '…' },
  ]
  return (
    <>
      <div className="page-head"><div><h1>Settings</h1><p className="muted">Connection status and demo tools.</p></div></div>
      <section className="card">
        <h2>System status</h2>
        <ul className="status-list">
          {rows.map(({ icon: I, label, ok, text }) => (
            <li key={label}><I size={18} /><div><strong>{label}</strong><p className="muted small">{text}</p></div>
              <span className={`pill ${ok ? 'pill-ok' : 'pill-off'}`}>{ok ? 'Ready' : 'Not set'}</span></li>
          ))}
        </ul>
      </section>

      <section className="card">
        <h2>Demo data</h2>
        <p className="muted">Sample items are labelled "Sample" and have dates relative to today so every reminder group is shown. They also add a short activity history for the Waste Tracker.</p>
        <div className="row">
          <button className="btn btn-primary" disabled={busy} onClick={() => run(api.seedDemo, (r) => `Added ${r.added} sample items`)}>Load sample data</button>
          <button className="btn btn-ghost" disabled={busy} onClick={() => run(api.clearDemo, (r) => `Removed ${r.removed} sample items`)}>Remove sample data</button>
        </div>
      </section>

      <section className="card">
        <h2>Privacy and reminders</h2>
        <ul className="plain">
          <li>Label photos are processed in memory on the server for OCR and are not stored.</li>
          <li>ExpiryEye keeps only the item details you confirm.</li>
          <li>Reminders appear in the app two days before and on the labelled date. Browser or email notifications are not enabled.</li>
          <li>ExpiryEye tracks printed dates. It cannot tell whether food is safe to eat.</li>
        </ul>
      </section>

      {authEnabled && (
        <section className="card">
          <h2>Account</h2><p className="muted">Signed in as {user?.email}</p>
          <button className="btn btn-ghost" onClick={signOut}><LogOut size={17} /> Sign out</button>
        </section>
      )}
    </>
  )
}
