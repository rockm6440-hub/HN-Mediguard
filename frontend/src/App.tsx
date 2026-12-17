import { useEffect, useState, type FormEvent } from 'react'
import { HeartPulse, LogIn, UserPlus } from 'lucide-react'
import RoleWorkspace from './RoleWorkspace'

type User = { id: number; full_name: string; email: string; role: 'admin' | 'doctor' | 'patient' }

const field = 'w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100'

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [role, setRole] = useState<'patient' | 'doctor'>('patient')
  const [specialization, setSpecialization] = useState('')
  const [licenseNumber, setLicenseNumber] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    fetch('/api/auth/me', { credentials: 'include' })
      .then(async response => {
        if (response.ok) {
          const data = await response.json()
          setUser({ id: data.id, full_name: data.full_name, email: data.email, role: data.role })
        }
      })
      .catch(() => setUser(null))
      .finally(() => setLoading(false))
  }, [])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true); setError(''); setNotice('')
    try {
      const endpoint = mode === 'login' ? '/api/auth/login' : '/api/auth/register'
      const body = mode === 'login'
        ? { email, password }
        : { full_name: fullName, email, password, role, specialization, license_number: licenseNumber }
      const response = await fetch(endpoint, {
        method: 'POST', credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.error || 'Request failed')
      if (mode === 'register') {
        setNotice(data.message || 'Registration submitted for administrator approval.')
        setMode('login'); setPassword('')
      } else {
        const current = await fetch('/api/auth/me', { credentials: 'include' })
        const currentUser = await current.json()
        if (!current.ok) throw new Error(currentUser.error || 'Could not verify login session')
        setUser({ id: currentUser.id, full_name: currentUser.full_name, email: currentUser.email, role: currentUser.role })
      }
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to connect to MediGuard.') }
    finally { setBusy(false) }
  }

  async function logout() {
    try { await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' }) }
    finally { setUser(null); setPassword(''); setMode('login') }
  }

  if (loading) return <div className="flex min-h-screen items-center justify-center bg-slate-50"><div className="text-center"><HeartPulse className="mx-auto mb-3 text-teal-700" size={38} /><p className="text-sm text-slate-500">Loading secure medical workspace…</p></div></div>
  if (user) return <RoleWorkspace user={user} onLogout={logout} />

  return <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
    <div className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-7 shadow-xl sm:p-9">
      <div className="mb-8 flex items-center gap-3"><div className="rounded-2xl bg-teal-700 p-3 text-white"><HeartPulse size={27} /></div><div><h1 className="text-xl font-bold text-slate-900">HN-MediGuard</h1><p className="text-xs text-slate-500">AI medical management platform</p></div></div>
      <h2 className="text-2xl font-bold text-slate-900">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2>
      <p className="mt-2 text-sm text-slate-500">{mode === 'login' ? 'Sign in to your secure role-based workspace.' : 'Register as a patient or healthcare professional.'}</p>
      <form onSubmit={submit} className="mt-7 space-y-4">
        {mode === 'register' && <>
          <div><label className="mb-1.5 block text-sm font-medium">Full name</label><input required value={fullName} onChange={e => setFullName(e.target.value)} className={field} placeholder="Your full name" /></div>
          <div><label className="mb-1.5 block text-sm font-medium">Account type</label><select value={role} onChange={e => setRole(e.target.value as 'patient' | 'doctor')} className={field}><option value="patient">Patient</option><option value="doctor">Doctor / clinician</option></select></div>
          {role === 'doctor' && <>
            <div><label className="mb-1.5 block text-sm font-medium">Specialization</label><input required value={specialization} onChange={e => setSpecialization(e.target.value)} className={field} placeholder="e.g. General Medicine" /></div>
            <div><label className="mb-1.5 block text-sm font-medium">Professional license number</label><input required value={licenseNumber} onChange={e => setLicenseNumber(e.target.value)} className={field} /></div>
          </>}
        </>}
        <div><label className="mb-1.5 block text-sm font-medium">Email address</label><input type="email" required autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} className={field} placeholder="you@example.com" /></div>
        <div><label className="mb-1.5 block text-sm font-medium">Password</label><input type="password" required minLength={10} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={e => setPassword(e.target.value)} className={field} placeholder="At least 10 characters" /></div>
        {error && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
        {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</div>}
        <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 py-3 font-semibold text-white hover:bg-teal-800 disabled:opacity-50">{mode === 'login' ? <LogIn size={17} /> : <UserPlus size={17} />}{busy ? 'Please wait…' : mode === 'login' ? 'Sign in securely' : 'Submit registration'}</button>
      </form>
      <div className="mt-6 border-t border-slate-100 pt-5 text-center"><button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(''); setNotice('') }} className="text-sm font-semibold text-teal-800">{mode === 'login' ? 'New here? Create an account' : 'Already registered? Sign in'}</button></div>
      <p className="mt-6 text-center text-xs leading-5 text-slate-400">Secure role-based access · Medication decision support only · Clinical findings require qualified professional review.</p>
    </div>
  </div>
}
