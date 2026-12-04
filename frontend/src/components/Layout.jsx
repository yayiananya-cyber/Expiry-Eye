import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Package, ScanLine, Radar, ChefHat, BarChart3, Thermometer, Settings as Cog, Bell, AlertTriangle,
} from 'lucide-react'
import Logo from './Logo'
import { useInventory } from '../services/InventoryContext'

export const NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/pantry', label: 'Digital Pantry', short: 'Pantry', icon: Package },
  { to: '/scan', label: 'Smart Scan', short: 'Scan', icon: ScanLine },
  { to: '/radar', label: 'Expiry Radar', short: 'Radar', icon: Radar },
  { to: '/recipes', label: 'Recipe Rescue', short: 'Recipes', icon: ChefHat },
  { to: '/waste', label: 'Waste Tracker', short: 'Waste', icon: BarChart3 },
  { to: '/storage', label: 'Storage Assistant', short: 'Storage', icon: Thermometer },
  { to: '/settings', label: 'Settings', short: 'Settings', icon: Cog },
]

export default function Layout({ children }) {
  const { alerts, error, health } = useInventory()
  return (
    <div className="shell">
      <aside className="sidebar">
        <NavLink to="/" className="sidebar-logo" aria-label="ExpiryEye home"><Logo /></NavLink>
        <nav aria-label="Main">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Icon size={19} /> <span>{label}</span>
              {to === '/radar' && alerts.length > 0 && <span className="nav-count">{alerts.length}</span>}
            </NavLink>
          ))}
        </nav>
        <p className="sidebar-tagline">Scan it. Track it. Save it.</p>
      </aside>

      <div className="main">
        <header className="topbar">
          <NavLink to="/" className="topbar-logo"><Logo size={30} /></NavLink>
          <NavLink to="/radar" className="bell" aria-label={`${alerts.length} reminders`}>
            <Bell size={20} />{alerts.length > 0 && <span className="bell-count">{alerts.length}</span>}
          </NavLink>
        </header>

        {error && (
          <div className="banner banner-error" role="alert">
            <AlertTriangle size={18} /> {error}
          </div>
        )}
        {health?.storage_backend === 'local_json' && (
          <div className="banner banner-info">
            Development storage: Firestore is not configured, so items are saved to a local file on the server.
            Add Firebase credentials to use Firestore (see the README).
          </div>
        )}
        <main className="page">{children}</main>
      </div>

      <nav className="bottom-nav" aria-label="Main">
        {NAV.map(({ to, short, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={({ isActive }) => `bn-link ${isActive ? 'active' : ''}`}>
            <Icon size={20} /><span>{short || label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
