import { useState, type FormEvent } from 'react'
import { Activity, ArrowRight, Eye, EyeOff, ShieldCheck } from 'lucide-react'
import { useAuth } from './auth-context'

export default function LoginPage() {
  const { login } = useAuth()
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [password, setPassword] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const submittedPassword = password
    setPassword('')
    setError('')
    setLoading(true)
    try {
      await login(String(form.get('username')).trim(), submittedPassword)
    } catch (reason) {
      setError(reason instanceof TypeError ? 'Cannot connect. Please try again.' : 'Unable to sign in. Check your credentials and connection.')
    } finally {
      setLoading(false)
    }
  }

  return <div className="login-page">
    <header className="topbar"><div className="brand"><span className="brand-icon"><Activity size={21} /></span><span>NetPulse</span></div><span className="topbar-label">NETWORK OPERATIONS</span></header>
    <main className="login-main">
      <div className="login-mark"><ShieldCheck size={30} aria-hidden="true" /></div>
      <p className="eyebrow">NETPULSE / SECURE ACCESS</p>
      <h1>Sign in</h1>
      <form className="login-form" onSubmit={submit}>
        <label htmlFor="username">Username</label>
        <input id="username" name="username" autoComplete="username" required maxLength={64} pattern="[A-Za-z0-9_-]+" autoFocus disabled={loading} />
        <label htmlFor="password">Password</label>
        <div className="password-control"><input id="password" name="password" type={visible ? 'text' : 'password'} autoComplete="current-password" required maxLength={1024} value={password} onChange={(event) => setPassword(event.target.value)} disabled={loading} /><button className="icon-button" type="button" title={visible ? 'Hide password' : 'Show password'} aria-label={visible ? 'Hide password' : 'Show password'} aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary-button login-submit" type="submit" disabled={loading}>{loading ? 'Signing in...' : 'Sign in'}<ArrowRight size={17} aria-hidden="true" /></button>
      </form>
    </main>
    <footer className="login-footer">NETPULSE / NETWORK OPERATIONS</footer>
  </div>
}