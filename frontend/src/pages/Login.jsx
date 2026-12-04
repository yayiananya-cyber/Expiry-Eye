import { useState } from 'react'
import Logo from '../components/Logo'
import { signIn, signUp } from '../services/firebase'

// Only rendered when Firebase Authentication is enabled.
export default function Login() {
  const [mode, setMode] = useState('in')
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr('')
    try { await (mode === 'in' ? signIn(email, pw) : signUp(email, pw)) }
    catch (ex) { setErr(ex.code === 'auth/invalid-credential' ? 'Email or password is incorrect.' : ex.message) }
    finally { setBusy(false) }
  }
  return (
    <div className="login">
      <form className="card login-card" onSubmit={submit}>
        <Logo size={44} />
        <p className="muted">Scan it. Track it. Save it.</p>
        <label className="field"><span>Email</span><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></label>
        <label className="field"><span>Password</span><input type="password" value={pw} onChange={(e) => setPw(e.target.value)} minLength={6} required autoComplete={mode === 'in' ? 'current-password' : 'new-password'} /></label>
        {err && <p className="field-error" role="alert">{err}</p>}
        <button className="btn btn-primary wide" disabled={busy}>{mode === 'in' ? 'Sign in' : 'Create account'}</button>
        <button type="button" className="btn btn-ghost wide" onClick={() => setMode(mode === 'in' ? 'up' : 'in')}>
          {mode === 'in' ? 'Create an account' : 'I already have an account'}
        </button>
      </form>
    </div>
  )
}
