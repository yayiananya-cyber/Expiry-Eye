import { createContext, useContext, useEffect, useState } from 'react'
import { authEnabled, watchUser, logOut } from './firebase'

const AuthCtx = createContext({ user: null, ready: true, authEnabled: false, signOut: () => {} })
export const useAuth = () => useContext(AuthCtx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(!authEnabled)
  useEffect(() => watchUser((u) => { setUser(u); setReady(true) }), [])
  return (
    <AuthCtx.Provider value={{ user, ready, authEnabled, signOut: logOut }}>{children}</AuthCtx.Provider>
  )
}
