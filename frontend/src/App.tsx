
import { useEffect, useState, type FormEvent } from 'react'
import {
  Activity, LayoutDashboard, Users, FileText, Pill,
  ShieldCheck, Settings, Bell, Search, Plus,
  AlertTriangle, CheckCircle2, Clock, ChevronRight,
  Menu, HeartPulse, LogOut
} from 'lucide-react'
import {
  ResponsiveContainer, AreaChart, Area, XAxis, Tooltip,
  PieChart, Pie, Cell
} from 'recharts'

type User = {
  id: number
  full_name: string
  email: string
  role: 'admin' | 'doctor' | 'patient'
}

const activity = [
  { day: 'Mon', value: 12 },
  { day: 'Tue', value: 19 },
  { day: 'Wed', value: 15 },
  { day: 'Thu', value: 27 },
  { day: 'Fri', value: 21 },
  { day: 'Sat', value: 32 },
  { day: 'Sun', value: 25 },
]

const risks = [
  { name: 'Low risk', value: 68, color: '#10b981' },
  { name: 'Moderate', value: 22, color: '#f59e0b' },
  { name: 'High risk', value: 10, color: '#ef4444' },
]

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Patients', icon: Users },
  { name: 'Medical Records', icon: FileText },
  { name: 'Medications', icon: Pill },
  { name: 'AI Medication Safety', icon: ShieldCheck },
]

function App() {
  const [user, setUser] = useState<User | null>(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loginError, setLoginError] = useState('')
  const [loginLoading, setLoginLoading] = useState(false)
  const [active, setActive] = useState('Overview')
  const [menuOpen, setMenuOpen] = useState(false)

  // Verify existing Flask session when the application opens.
  useEffect(() => {
    fetch('/api/auth/me', { credentials: 'include' })
      .then(async (response) => {
        if (response.ok) {
          const data = await response.json()
          setUser({
            id: data.id,
            full_name: data.full_name,
            email: data.email,
            role: data.role,
          })
        }
      })
      .catch(() => {
        setUser(null)
      })
      .finally(() => {
        setAuthLoading(false)
      })
  }, [])

  // Login using the existing Flask authentication API.
  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoginError('')
    setLoginLoading(true)

    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      })

      const data = await response.json()

      if (!response.ok) {
        setLoginError(data.error || 'Login failed')
        return
      }

      const currentResponse = await fetch('/api/auth/me', {
        credentials: 'include',
      })

      if (!currentResponse.ok) {
        setLoginError('Login succeeded, but session verification failed.')
        return
      }

      const currentUser = await currentResponse.json()

      setUser({
        id: currentUser.id,
        full_name: currentUser.full_name,
        email: currentUser.email,
        role: currentUser.role,
      })

      setPassword('')
    } catch {
      setLoginError(
        'Cannot connect to the server. Make sure Flask is running on port 5000.'
      )
    } finally {
      setLoginLoading(false)
    }
  }

  // Logout using Flask and clear the frontend session.
  async function handleLogout() {
    try {
      await fetch('/api/auth/logout', {
        method: 'POST',
        credentials: 'include',
      })
    } finally {
      setUser(null)
      setPassword('')
      setActive('Overview')
    }
  }

  // Loading screen.
  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <HeartPulse className="mx-auto mb-3 text-teal-600" size={38} />
          <p className="font-medium text-slate-600">
            Verifying your MediGuard session...
          </p>
        </div>
      </div>
    )
  }

  // Login page: dashboard is not rendered without a session.
  if (!user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-100 px-5 py-10">
        <div className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-8 shadow-xl">
          <div className="mb-8 flex items-center gap-3">
            <div className="rounded-xl bg-teal-600 p-3 text-white">
              <HeartPulse size={28} />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">
                HN-MediGuard
              </h1>
              <p className="text-xs text-slate-500">
                Medical Intelligence Platform
              </p>
            </div>
          </div>

          <h2 className="text-2xl font-bold text-slate-900">
            Welcome back
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Sign in to access your secure medical workspace.
          </p>

          <form onSubmit={handleLogin} className="mt-7 space-y-5">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">
                Email address
              </label>
              <input
                type="email"
                required
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-slate-300 px-4 py-3 outline-none transition focus:border-teal-600 focus:ring-2 focus:ring-teal-100"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">
                Password
              </label>
              <input
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-xl border border-slate-300 px-4 py-3 outline-none transition focus:border-teal-600 focus:ring-2 focus:ring-teal-100"
              />
            </div>

            {loginError && (
              <div className="rounded-xl border border-red-100 bg-red-50 p-3 text-sm text-red-700">
                {loginError}
              </div>
            )}

            <button
              type="submit"
              disabled={loginLoading}
              className="w-full rounded-xl bg-teal-600 py-3 font-semibold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loginLoading ? 'Signing in...' : 'Sign in securely'}
            </button>
          </form>

          <div className="mt-7 border-t border-slate-100 pt-5 text-center">
            <p className="text-xs text-slate-400">
              Secure access · Role-based medical management
            </p>
          </div>
        </div>
      </div>
    )
  }

  // Role-based navigation.
  const visibleNavigation =
    user.role === 'admin'
      ? navigation
      : user.role === 'doctor'
        ? navigation.filter((item) =>
            ['Overview', 'Patients', 'Medical Records', 'Medications', 'AI Medication Safety'].includes(item.name)
          )
        : navigation.filter((item) =>
            ['Overview', 'Medical Records', 'Medications', 'AI Medication Safety'].includes(item.name)
          )

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <aside
        className={`${
          menuOpen ? 'flex' : 'hidden'
        } fixed inset-y-0 left-0 z-30 w-64 flex-col border-r border-slate-200 bg-white p-5 md:flex`}
      >
        <div className="mb-10 flex items-center gap-3">
          <div className="rounded-xl bg-teal-600 p-2.5 text-white">
            <HeartPulse size={25} />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">
              HN-MediGuard
            </h1>
            <p className="text-xs text-slate-400">
              Medical Intelligence Platform
            </p>
          </div>
        </div>

        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Workspace
        </p>

        <nav className="space-y-1">
          {visibleNavigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              onClick={() => {
                setActive(name)
                setMenuOpen(false)
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium transition ${
                active === name
                  ? 'bg-teal-50 text-teal-700'
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Icon size={19} />
              {name}
              {name === 'AI Medication Safety' && (
                <span className="ml-auto rounded-full bg-teal-100 px-2 py-0.5 text-xs text-teal-700">
                  AI
                </span>
              )}
            </button>
          ))}
        </nav>

        <div className="mt-auto space-y-1">
          {user.role === 'admin' && (
            <button
              onClick={() => setActive('Settings')}
              className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-500 hover:bg-slate-50"
            >
              <Settings size={19} />
              Settings
            </button>
          )}

          <div className="mt-5 flex items-center gap-3 rounded-xl bg-slate-50 p-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-teal-100 font-bold uppercase text-teal-700">
              {user.full_name.charAt(0)}
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">
                {user.full_name}
              </p>
              <p className="text-xs capitalize text-slate-400">
                {user.role}
              </p>
            </div>
          </div>

          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm text-red-600 hover:bg-red-50"
          >
            <LogOut size={19} />
            Logout
          </button>
        </div>
      </aside>

      <main className="md:ml-64">
        <header className="sticky top-0 z-20 flex h-20 items-center justify-between border-b border-slate-200 bg-white/90 px-5 backdrop-blur md:px-9">
          <div className="flex items-center gap-3">
            <button
              className="md:hidden"
              onClick={() => setMenuOpen(!menuOpen)}
            >
              <Menu />
            </button>
            <div>
              <p className="text-sm text-slate-400">
                Workspace / {active}
              </p>
              <h2 className="text-xl font-bold">{active}</h2>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button className="hidden rounded-xl border border-slate-200 p-2.5 text-slate-500 sm:block">
              <Search size={19} />
            </button>
            <button className="relative rounded-xl border border-slate-200 p-2.5 text-slate-500">
              <Bell size={19} />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-red-500" />
            </button>
            <div className="hidden h-9 w-9 items-center justify-center rounded-full bg-teal-100 font-semibold uppercase text-teal-700 sm:flex">
              {user.full_name.charAt(0)}
            </div>
          </div>
        </header>

        <div className="space-y-7 p-5 md:p-9">
          <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm text-slate-500">
                Healthcare intelligence at a glance
              </p>
              <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">
                Welcome, {user.full_name}
              </h1>
              <p className="mt-1 text-sm text-slate-500">
                Monitor patient care and medication safety from one place.
              </p>
            </div>

            {user.role !== 'patient' && (
              <button
                onClick={() => setActive('Patients')}
                className="flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-teal-700"
              >
                <Plus size={18} />
                Manage patients
              </button>
            )}
          </section>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              {
                label: 'Total patients',
                value: '—',
                note: 'Registered patients',
                icon: Users,
                color: 'text-blue-600',
                bg: 'bg-blue-50',
              },
              {
                label: 'Medical records',
                value: '—',
                note: 'Uploaded records',
                icon: FileText,
                color: 'text-violet-600',
                bg: 'bg-violet-50',
              },
              {
                label: 'Medication reviews',
                value: '—',
                note: 'Assessments completed',
                icon: Pill,
                color: 'text-teal-600',
                bg: 'bg-teal-50',
              },
              {
                label: 'Safety alerts',
                value: '—',
                note: 'Require clinical review',
                icon: AlertTriangle,
                color: 'text-amber-600',
                bg: 'bg-amber-50',
              },
            ].map(({ label, value, note, icon: Icon, color, bg }) => (
              <div
                key={label}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-slate-500">
                    {label}
                  </span>
                  <span className={`rounded-xl p-2.5 ${bg} ${color}`}>
                    <Icon size={20} />
                  </span>
                </div>
                <p className="mt-4 text-3xl font-bold text-slate-900">
                  {value}
                </p>
                <p className="mt-1 text-xs text-slate-400">{note}</p>
              </div>
            ))}
          </section>

          <section className="grid gap-5 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm xl:col-span-2">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-slate-900">
                    Medication assessment activity
                  </h3>
                  <p className="mt-1 text-xs text-slate-400">
                    Illustrative weekly activity · demo data
                  </p>
                </div>
                <span className="rounded-lg bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-700">
                  Last 7 days
                </span>
              </div>

              <div className="mt-6 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={activity}>
                    <defs>
                      <linearGradient
                        id="activityFill"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#0d9488"
                          stopOpacity={0.22}
                        />
                        <stop
                          offset="95%"
                          stopColor="#0d9488"
                          stopOpacity={0}
                        />
                      </linearGradient>
                    </defs>
                    <XAxis
                      dataKey="day"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                    />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#0d9488"
                      strokeWidth={3}
                      fill="url(#activityFill)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="font-bold text-slate-900">
                Risk distribution
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Illustrative data · not live assessments
              </p>

              <div className="relative mt-4 h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={risks}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={55}
                      outerRadius={78}
                      paddingAngle={4}
                    >
                      {risks.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-2xl font-bold">Demo</span>
                  <span className="text-xs text-slate-400">
                    Distribution
                  </span>
                </div>
              </div>

              <div className="mt-2 space-y-3">
                {risks.map((risk) => (
                  <div
                    key={risk.name}
                    className="flex items-center justify-between text-sm"
                  >
                    <span className="flex items-center gap-2 text-slate-500">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ background: risk.color }}
                      />
                      {risk.name}
                    </span>
                    <span className="font-semibold">{risk.value}%</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="grid gap-5 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-900">
                  Clinical safety workflow
                </h3>
                <ShieldCheck className="text-teal-600" />
              </div>

              <div className="mt-5 space-y-4">
                {[
                  {
                    icon: FileText,
                    title: 'Upload medical document',
                    desc: 'Extract medicine details from reports and prescriptions.',
                    status: 'Available',
                  },
                  {
                    icon: Activity,
                    title: 'Run medication assessment',
                    desc: 'Review interactions, allergies and unresolved medicines.',
                    status: 'Available',
                  },
                  {
                    icon: CheckCircle2,
                    title: 'Clinical review',
                    desc: 'A qualified clinician verifies findings before decisions.',
                    status: 'Required',
                  },
                ].map((item) => (
                  <div
                    key={item.title}
                    className="flex gap-4 rounded-xl bg-slate-50 p-4"
                  >
                    <div className="rounded-xl bg-white p-3 text-teal-700 shadow-sm">
                      <item.icon size={20} />
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-semibold">{item.title}</p>
                      <p className="mt-1 text-xs leading-5 text-slate-500">
                        {item.desc}
                      </p>
                    </div>
                    <span className="self-start whitespace-nowrap rounded-full bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-700">
                      {item.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="font-bold text-slate-900">System status</h3>
              <p className="mt-1 text-xs text-slate-400">
                Application components
              </p>

              <div className="mt-5 space-y-4">
                {[
                  ['Frontend interface', 'Running', CheckCircle2],
                  ['Medication intelligence', 'Backend available', Clock],
                  ['Patient management', 'Backend available', Clock],
                  ['AI document analysis', 'Backend available', Clock],
                ].map(([name, status, Icon]) => (
                  <div
                    key={name as string}
                    className="flex items-center justify-between border-b border-slate-100 pb-4 last:border-0"
                  >
                    <span className="text-sm text-slate-600">
                      {name as string}
                    </span>
                    <span className="flex items-center gap-2 text-xs text-slate-500">
                      <Icon size={15} />
                      {status as string}
                    </span>
                  </div>
                ))}
              </div>

              <button
                onClick={() => setActive('AI Medication Safety')}
                className="mt-2 flex w-full items-center justify-between rounded-xl bg-slate-50 p-3 text-sm font-semibold text-teal-700 hover:bg-teal-50"
              >
                Open medication safety
                <ChevronRight size={18} />
              </button>
            </div>
          </section>

          <footer className="pb-4 text-center text-xs leading-5 text-slate-400">
            HN-MediGuard · AI-assisted medication safety and medical management.
            <br />
            Clinical decision support only. All findings require qualified
            healthcare professional review.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
