import { Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './services/AuthContext'
import { InventoryProvider } from './services/InventoryContext'
import { ToastProvider } from './components/Toast'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Pantry from './pages/Pantry'
import Scan from './pages/Scan'
import Radar from './pages/Radar'
import Recipes from './pages/Recipes'
import Waste from './pages/Waste'
import Storage from './pages/Storage'
import Settings from './pages/Settings'
import Login from './pages/Login'

function Gate() {
  const { user, ready, authEnabled } = useAuth()
  if (!ready) return <div className="splash">Loading…</div>
  if (authEnabled && !user) return <Login />
  return (
    <InventoryProvider>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/pantry" element={<Pantry />} />
          <Route path="/scan" element={<Scan />} />
          <Route path="/radar" element={<Radar />} />
          <Route path="/recipes" element={<Recipes />} />
          <Route path="/waste" element={<Waste />} />
          <Route path="/storage" element={<Storage />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </InventoryProvider>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <Gate />
      </ToastProvider>
    </AuthProvider>
  )
}
