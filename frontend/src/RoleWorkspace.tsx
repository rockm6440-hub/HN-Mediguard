import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  Activity, AlertTriangle, Bot, CheckCircle2, ClipboardList, FileText,
  HeartPulse, LayoutDashboard, LogOut, ShieldCheck, Stethoscope,
  Upload, Users, UserRound, Send, RefreshCw, Menu, X, UserPlus
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts'
import { api } from './api'

type Role = 'admin' | 'doctor' | 'patient'
type User = { id: number; full_name: string; email: string; role: Role }
type Row = {
  id?: number
  full_name?: string
  email?: string
  role?: string
  account_status?: string
  approval_status?: string
  specialization?: string
  license_number?: string
  created_at?: string
  doctor_name?: string
  patient_name?: string
  date_of_birth?: string
  allergies?: string
  medical_history?: string
  filename?: string
  record_type?: string
  review_status?: string
  has_original_file?: boolean
  clinical_review_required?: boolean
  kind?: string
  assigned_patients?: number
  medical_records?: number
  pending_reviews?: number
  medication_assessments?: number
  users?: number
  pending_accounts?: number
  audit_events?: number
  actor_name?: string
  actor_role?: string
  action?: string
  target_id?: number
  target_type?: string
  details?: string
  ip_address?: string
  extracted_text?: string
  structured_data?: unknown
  message?: string
  result?: unknown
  answer?: string
  error?: string
  label?: string
  unit?: string
  value?: number
  [key: string]: unknown
}

type WorkspaceData = {
  doctors?: Row[]
  patients?: Row[]
  pendingDoctors?: Row[]
  pendingPatients?: Row[]
  assignments?: Row[]
  dashboard?: Row
  profile?: Row
  records?: Row[]
  assessments?: Row[]
  recordGroups?: Array<{ patient: Row; records: Row[] }>
  system?: Row
  auditLogs?: Row[]
  labTrends?: Row[]
}

const styles = {
  panel: 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm',
  button: 'inline-flex items-center justify-center gap-2 rounded-xl bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50',
  secondary: 'inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50',
  input: 'w-full rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-sm outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100',
  label: 'mb-1.5 block text-sm font-medium text-slate-700',
}

function Card({ title, value, note, icon: Icon }: { title: string; value: string | number; note: string; icon: LucideIcon }) {
  return <div className={styles.panel}>
    <div className="flex items-center justify-between">
      <p className="text-sm font-medium text-slate-500">{title}</p>
      <span className="rounded-xl bg-teal-50 p-2.5 text-teal-700"><Icon size={19} /></span>
    </div>
    <p className="mt-4 text-3xl font-bold text-slate-900">{value}</p>
    <p className="mt-1 text-xs text-slate-500">{note}</p>
  </div>
}

function Empty({ text }: { text: string }) {
  return <div className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">{text}</div>
}

function JsonPanel({ value }: { value: unknown }) {
  return <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-950 p-4 text-xs leading-5 text-emerald-100">{JSON.stringify(value, null, 2)}</pre>
}

function AssessmentVisual({ value }: { value: unknown }) {
  if (!value || typeof value !== 'object') return null
  const root = value as {
    visualization?: {
      severity_distribution?: Record<string, unknown>
    }
  }
  const distribution = root.visualization?.severity_distribution
  if (!distribution) return null

  const data = Object.entries(distribution)
    .map(([severity, count]) => ({
      severity,
      count: typeof count === 'number' ? count : 0
    }))
    .filter(item => item.count > 0)

  if (!data.length) return null

  return <div className="mb-4 rounded-xl border border-slate-200 p-4">
    <h4 className="mb-3 text-sm font-semibold">Evidence severity distribution</h4>
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="severity" />
          <YAxis allowDecimals={false} />
          <Tooltip />
          <Bar dataKey="count" fill="#0f766e" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
    <p className="mt-2 text-xs text-slate-500">Counts reflect available DDInter evidence records, not a safety conclusion.</p>
  </div>
}

function LaboratoryTrendChart({ values }: { values: Row[] }) {
  const groups = new Map<string, Row[]>()
  for (const item of values) {
    const key = `${String(item.label || 'Laboratory value')}|${String(item.unit || '')}`
    const group = groups.get(key) || []
    group.push(item)
    groups.set(key, group)
  }

  if (!groups.size) return null

  return <div className={styles.panel}>
    <h3 className="mb-2 font-bold">Laboratory trends</h3>
    <p className="mb-4 text-xs text-slate-500">Only numeric values extracted from saved reports are shown. Compare units and source reports before interpretation.</p>
    {Array.from(groups.entries()).map(([key, points]) => {
      const [label, unit] = key.split('|')
      const data = points
        .filter(point => typeof point.value === 'number')
        .map(point => ({
          date: String(point.created_at || '').slice(0, 10),
          value: point.value
        }))
      if (!data.length) return null
      return <div key={key} className="mb-6">
        <p className="mb-2 text-sm font-semibold">{label}{unit ? ` (${unit})` : ''}</p>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="value" name={label} stroke="#0f766e" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    })}
  </div>
}

export default function RoleWorkspace({ user, onLogout }: { user: User; onLogout: () => void }) {
  const adminNav = [
    ['Overview', LayoutDashboard], ['Approvals', CheckCircle2], ['Patients', Users],
    ['Doctors', Stethoscope], ['Assignments', UserPlus], ['System & Audit', Activity]
  ] as const
  const doctorNav = [
    ['Overview', LayoutDashboard], ['My Patients', Users], ['Medical Records', FileText],
    ['AI Medication Safety', ShieldCheck], ['Clinical AI', Bot]
  ] as const
  const patientNav = [
    ['Overview', LayoutDashboard], ['My Records', FileText], ['My Profile', UserRound],
    ['AI Assistant', Bot]
  ] as const
  const nav = user.role === 'admin' ? adminNav : user.role === 'doctor' ? doctorNav : patientNav
  const [active, setActive] = useState('Overview')
  const [menuOpen, setMenuOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [data, setData] = useState<WorkspaceData>({})
  const [selectedPatient, setSelectedPatient] = useState('')
  const [medicines, setMedicines] = useState('')
  const [assessment, setAssessment] = useState<unknown>(null)
  const [recordDetails, setRecordDetails] = useState<Row | null>(null)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<{ role: 'user' | 'assistant'; text: string }[]>([
    { role: 'assistant', text: 'Hello. I can help explain information saved in your MediGuard medical record, recorded medicines, allergies and medication assessment findings. What would you like to understand?' }
  ])
  const [doctorMessages, setDoctorMessages] = useState<{ role: 'user' | 'assistant'; text: string }[]>([
    { role: 'assistant', text: 'I can summarize the selected patient’s saved medication evidence, allergies, missing information and DDInter findings. I cannot diagnose, prescribe or discontinue treatment.' }
  ])
  const [doctorQuestion, setDoctorQuestion] = useState('')
  const [profileForm, setProfileForm] = useState({ date_of_birth: '', allergies: '', medical_history: '' })
  const [doctorId, setDoctorId] = useState('')
  const [patientId, setPatientId] = useState('')

  const load = useCallback(async () => {
    setBusy(true); setError(''); setNotice('')
    try {
      if (user.role === 'admin') {
        const [doctors, patients, pendingDoctors, pendingPatients, assignments, system, auditLogs] = await Promise.all([
          api<Row[]>('/api/admin/doctors'), api<Row[]>('/api/admin/patients'),
          api<Row[]>('/api/admin/doctors/pending'), api<Row[]>('/api/admin/patients/pending'),
          api<Row[]>('/api/admin/assignments'), api<Row>('/api/admin/system-status'),
          api<Row[]>('/api/admin/audit-logs')
        ])
        setData({ doctors, patients, pendingDoctors, pendingPatients, assignments, system, auditLogs })
      } else if (user.role === 'doctor') {
        if (active === 'Overview') {
          const [dashboard, patients] = await Promise.all([
            api<Row>('/api/doctor/dashboard'), api<Row[]>('/api/doctor/patients')
          ])
          setData({ dashboard, patients })
        } else if (active === 'My Patients') {
          const patients = await api<Row[]>('/api/doctor/patients')
          setData({ patients })
          if (!selectedPatient && patients.length) setSelectedPatient(String(patients[0].id))
        } else if (active === 'Medical Records') {
          const patients = await api<Row[]>('/api/doctor/patients')
          const recordGroups = await Promise.all(patients.map(async p => ({
            patient: p, records: await api<Row[]>(`/api/doctor/patients/${p.id}/records`)
          })))
          setData({ patients, recordGroups })
        } else {
          const patients = await api<Row[]>('/api/doctor/patients')
          setData({ patients })
          if (!selectedPatient && patients.length) setSelectedPatient(String(patients[0].id))
        }
      } else {
        const [profile, records, assessments, labTrends] = await Promise.all([
          api<Row>('/api/patient/profile'), api<Row[]>('/api/patient/records'),
          api<Row[]>('/api/patient/assessments'),
          api<Row[]>('/api/patient/laboratory-trends')
        ])
        setData({ profile, records, assessments, labTrends })
        setProfileForm({
          date_of_birth: profile.date_of_birth || '',
          allergies: profile.allergies || '',
          medical_history: profile.medical_history || ''
        })
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load this workspace.')
    } finally { setBusy(false) }
  }, [active, selectedPatient, user.role])

  useEffect(() => { void load() }, [load])

  async function decide(role: 'doctors' | 'patients', id: number, decision: 'approved' | 'rejected') {
    setBusy(true); setError(''); setNotice('')
    try {
      await api(`/api/admin/${role}/${id}/decision`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision })
      })
      setNotice(`${role === 'doctors' ? 'Doctor' : 'Patient'} ${decision} successfully.`)
      await load()
    } catch (e) { setError(e instanceof Error ? e.message : 'Action failed.') }
    finally { setBusy(false) }
  }

  async function setUserStatus(id: number, status: 'active' | 'suspended') {
    setBusy(true); setError(''); setNotice('')
    try {
      await api(`/api/admin/users/${id}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
      })
      setNotice(`User status changed to ${status}.`)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not update user status.')
    } finally { setBusy(false) }
  }

  async function assignPatient(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(''); setNotice('')
    try {
      await api('/api/admin/assignments', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ doctor_id: Number(doctorId), patient_id: Number(patientId) })
      })
      setNotice('Patient assigned to doctor successfully.')
      setDoctorId(''); setPatientId(''); await load()
    } catch (e) { setError(e instanceof Error ? e.message : 'Assignment failed.') }
    finally { setBusy(false) }
  }

  async function submitAssessment(event: FormEvent) {
    event.preventDefault()
    if (!selectedPatient) { setError('Select an assigned patient first.'); return }
    const list = medicines.split(',').map(x => x.trim()).filter(Boolean)
    if (!list.length) { setError('Enter at least one newly prescribed medicine.'); return }
    setBusy(true); setError(''); setAssessment(null)
    try {
      const result = await api(`/api/doctor/ai/patients/${selectedPatient}/assess`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ medications: list })
      })
      setAssessment(result); setNotice('Assessment saved. A qualified clinician must verify the findings.')
    } catch (e) { setError(e instanceof Error ? e.message : 'Assessment failed.') }
    finally { setBusy(false) }
  }

  async function uploadDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const fileInput = form.elements.namedItem('file') as HTMLInputElement
    const file = fileInput.files?.[0]
    if (!file) { setError('Choose a PDF or image to upload.'); return }
    const body = new FormData(); body.append('file', file)
    setBusy(true); setError(''); setNotice('')
    try {
      const result = await api<Row>('/api/patient/ai/analyze-document', { method: 'POST', body })
      setNotice(result.message || 'Document analyzed and saved for clinical review.')
      form.reset(); await load()
      setAssessment(result.result)
    } catch (e) { setError(e instanceof Error ? e.message : 'Document analysis failed.') }
    finally { setBusy(false) }
  }

  async function openRecord(recordId: number) {
    setBusy(true); setError('')
    try {
      setRecordDetails(await api<Row>(`/api/patient/records/${recordId}`))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load record details.')
    } finally { setBusy(false) }
  }

  async function verifyRecord(recordId: number) {
    if (!window.confirm('Have you compared the extracted text with the original document and confirmed that it is accurate?')) return
    setBusy(true); setError(''); setNotice('')
    try {
      await api(`/api/patient/records/${recordId}/verify-extraction`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirmed: true })
      })
      setNotice('Extraction marked as reviewed. A qualified clinician should still verify it.')
      await load()
      await openRecord(recordId)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not verify extraction.')
    } finally { setBusy(false) }
  }


  async function reviewRecord(recordId: number, decision: 'reviewed' | 'requires_follow_up') {
    const notes = window.prompt('Optional clinical review notes:')
    if (notes === null) return
    setBusy(true); setError(''); setNotice('')
    try {
      await api('/api/doctor/records/' + recordId + '/review', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, notes })
      })
      setNotice('Clinical review decision saved.')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not save review decision.')
    } finally { setBusy(false) }
  }

  async function askAssistant(event: FormEvent) {
    event.preventDefault()
    const text = question.trim()
    if (!text) return
    setQuestion('')
    setMessages(old => [...old, { role: 'user', text }])
    setBusy(true); setError('')
    try {
      const result = await api<Row>('/api/patient/assistant', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text })
      })
      setMessages(old => [...old, { role: 'assistant', text: result.answer || result.error || 'No answer was returned.' }])
    } catch (e) {
      setMessages(old => [...old, { role: 'assistant', text: e instanceof Error ? e.message : 'Assistant unavailable.' }])
    } finally { setBusy(false) }
  }

  async function askDoctorAssistant(event: FormEvent) {
    event.preventDefault()
    const text = doctorQuestion.trim()
    if (!text || !selectedPatient) {
      setError('Select an assigned patient and enter a question.')
      return
    }
    setDoctorQuestion('')
    setDoctorMessages(old => [...old, { role: 'user', text }])
    setBusy(true); setError('')
    try {
      const result = await api<Row>(
        `/api/doctor/ai/patients/${selectedPatient}/assistant`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: text })
        }
      )
      setDoctorMessages(old => [
        ...old,
        {
          role: 'assistant',
          text: typeof result.answer === 'string'
            ? result.answer
            : 'No answer was returned.'
        }
      ])
    } catch (e) {
      setDoctorMessages(old => [
        ...old,
        {
          role: 'assistant',
          text: e instanceof Error ? e.message : 'Doctor assistant unavailable.'
        }
      ])
    } finally { setBusy(false) }
  }

  async function saveProfile(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(''); setNotice('')
    try {
      await api('/api/patient/profile', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(profileForm)
      })
      setNotice('Your medical profile has been updated.')
      await load()
    } catch (e) { setError(e instanceof Error ? e.message : 'Profile update failed.') }
    finally { setBusy(false) }
  }

  const title = active
  const pendingCount = (data.pendingDoctors?.length || 0) + (data.pendingPatients?.length || 0)
  const activePatients = (data.patients || []).filter((p: Row) => p.account_status === 'active').length
  const latestAssessment = data.assessments?.[0]

  return <div className="min-h-screen bg-slate-50 text-slate-800">
    <aside className={`${menuOpen ? 'flex' : 'hidden'} fixed inset-y-0 left-0 z-40 w-72 flex-col border-r border-slate-200 bg-white p-5 md:flex`}>
      <div className="mb-9 flex items-center gap-3">
        <div className="rounded-xl bg-teal-700 p-2.5 text-white"><HeartPulse size={25} /></div>
        <div><p className="font-bold text-slate-900">HN-MediGuard</p><p className="text-xs text-slate-500">Medical intelligence workspace</p></div>
        <button className="ml-auto md:hidden" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X /></button>
      </div>
      <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">{user.role} workspace</p>
      <nav className="space-y-1">
        {nav.map(([name, Icon]) => <button key={name} onClick={() => { setActive(name); setMenuOpen(false) }}
          className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-semibold ${active === name ? 'bg-teal-50 text-teal-800' : 'text-slate-500 hover:bg-slate-50'}`}>
          <Icon size={18} />{name}
        </button>)}
      </nav>
      <div className="mt-auto border-t border-slate-100 pt-4">
        <div className="mb-3 rounded-xl bg-slate-50 p-3"><p className="truncate text-sm font-semibold">{user.full_name}</p><p className="text-xs capitalize text-slate-500">{user.role} · {user.email}</p></div>
        <button onClick={onLogout} className="flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold text-rose-600 hover:bg-rose-50"><LogOut size={17} />Sign out</button>
      </div>
    </aside>
    <main className="min-h-screen md:ml-72">
      <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur md:px-8">
        <div className="flex items-center gap-3">
          <button className="md:hidden" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu /></button>
          <div><p className="text-xs text-slate-400">HN-MediGuard / {user.role}</p><h1 className="font-bold text-slate-900">{title}</h1></div>
        </div>
        <button onClick={() => void load()} className={styles.secondary}><RefreshCw size={15} />Refresh</button>
      </header>
      <div className="mx-auto max-w-7xl space-y-6 p-4 md:p-8">
        {error && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
        {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</div>}
        {busy && <p className="text-xs font-medium text-teal-700">Loading / processing…</p>}

        {user.role === 'admin' && <>
          {active === 'Overview' && <section className="space-y-6">
            <div><p className="text-sm text-slate-500">System administration</p><h2 className="mt-1 text-2xl font-bold">Welcome, {user.full_name}</h2><p className="mt-1 text-sm text-slate-500">Manage account approvals, clinical teams and patient assignments.</p></div>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <Card title="Registered patients" value={data.patients?.length || 0} note={`${activePatients} active accounts`} icon={Users} />
              <Card title="Registered doctors" value={data.doctors?.length || 0} note="All doctor accounts" icon={Stethoscope} />
              <Card title="Pending approvals" value={pendingCount} note="Requires administrator action" icon={AlertTriangle} />
              <Card title="Care assignments" value={data.assignments?.length || 0} note="Doctor–patient links" icon={ClipboardList} />
            </div>
            <div className={styles.panel}><div className="mb-4 flex items-center justify-between"><h3 className="font-bold">Approval queue</h3><button className={styles.secondary} onClick={() => setActive('Approvals')}>Review requests</button></div>
              {pendingCount ? <div className="grid gap-3 md:grid-cols-2">
                {[...(data.pendingDoctors || []).map((x: Row) => ({ ...x, kind: 'Doctor' })), ...(data.pendingPatients || []).map((x: Row) => ({ ...x, kind: 'Patient' }))].slice(0, 6).map((x: Row) => <div key={String(x.kind || '') + String(x.id || '')} className="rounded-xl bg-slate-50 p-4"><p className="font-semibold">{x.full_name}</p><p className="text-xs text-slate-500">{x.kind} · {x.email}</p></div>)}
              </div> : <Empty text="No accounts are waiting for approval." />}
            </div>
          </section>}
          {active === 'Approvals' && <section className="space-y-5">
            <div><h2 className="text-xl font-bold">Account approvals</h2><p className="text-sm text-slate-500">Review new patient and doctor registrations.</p></div>
            {([
              ['Pending doctors', data.pendingDoctors || [], 'doctors'],
              ['Pending patients', data.pendingPatients || [], 'patients']
            ] as Array<[string, Row[], 'doctors' | 'patients']>).map(([heading, rows, kind]) => <div className={styles.panel} key={heading}><h3 className="mb-4 font-bold">{heading} ({rows.length})</h3>
              {rows.length ? <div className="divide-y divide-slate-100">{rows.map((row: Row) => <div key={row.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center"><div className="min-w-0 flex-1"><p className="font-semibold">{row.full_name}</p><p className="text-sm text-slate-500">{row.email}</p><p className="text-xs text-slate-400">{row.specialization || 'Patient account'} {row.license_number ? '· License: ' + row.license_number : ''}</p></div><div className="flex gap-2"><button disabled={busy} onClick={() => void decide(kind, row.id!, 'approved')} className={styles.button}><CheckCircle2 size={15} />Approve</button><button disabled={busy} onClick={() => void decide(kind, row.id!, 'rejected')} className={styles.secondary}>Reject</button></div></div>)}</div> : <Empty text="No pending requests." />}</div>)}
          </section>}
          {active === 'Patients' && <section className={styles.panel}><h2 className="mb-4 text-xl font-bold">Patient directory</h2>{data.patients?.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-400"><tr><th className="py-3">Patient</th><th>Email</th><th>Status</th><th>Action</th></tr></thead><tbody>{data.patients.map((p: Row) => <tr key={p.id} className="border-t border-slate-100"><td className="py-3 font-semibold">{p.full_name}</td><td>{p.email}</td><td><span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs">{p.account_status}</span></td><td>{p.account_status !== 'pending' && <button disabled={busy} className={styles.secondary} onClick={() => void setUserStatus(p.id!, p.account_status === 'active' ? 'suspended' : 'active')}>{p.account_status === 'active' ? 'Suspend' : 'Reactivate'}</button>}</td></tr>)}</tbody></table></div> : <Empty text="No patient accounts found." />}</section>}
          {active === 'Doctors' && <section className={styles.panel}><h2 className="mb-4 text-xl font-bold">Doctor directory</h2>{data.doctors?.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-400"><tr><th className="py-3">Doctor</th><th>Email</th><th>Specialization</th><th>Status</th><th>Action</th></tr></thead><tbody>{data.doctors.map((d: Row) => <tr key={d.id} className="border-t border-slate-100"><td className="py-3 font-semibold">{d.full_name}</td><td>{d.email}</td><td>{d.specialization || '—'}</td><td>{d.approval_status || d.account_status}</td><td>{d.account_status !== 'pending' && <button disabled={busy} className={styles.secondary} onClick={() => void setUserStatus(d.id!, d.account_status === 'active' ? 'suspended' : 'active')}>{d.account_status === 'active' ? 'Suspend' : 'Reactivate'}</button>}</td></tr>)}</tbody></table></div> : <Empty text="No doctor accounts found." />}</section>}
          {active === 'Assignments' && <section className="grid gap-5 xl:grid-cols-2">
            <form onSubmit={assignPatient} className={styles.panel}><h2 className="mb-4 text-xl font-bold">Assign a doctor</h2><label className={styles.label}>Approved doctor</label><select required value={doctorId} onChange={e => setDoctorId(e.target.value)} className={styles.input}><option value="">Choose doctor</option>{(data.doctors || []).filter((d: Row) => d.account_status === 'active' && d.approval_status === 'approved').map((d: Row) => <option key={d.id} value={d.id}>{d.full_name} · {d.specialization || 'Doctor'}</option>)}</select><label className={styles.label + ' mt-4'}>Active patient</label><select required value={patientId} onChange={e => setPatientId(e.target.value)} className={styles.input}><option value="">Choose patient</option>{(data.patients || []).filter((p: Row) => p.account_status === 'active').map((p: Row) => <option key={p.id} value={p.id}>{p.full_name}</option>)}</select><button disabled={busy} className={styles.button + ' mt-5'}>Save assignment</button></form>
            <div className={styles.panel}><h2 className="mb-4 text-xl font-bold">Current assignments</h2>{data.assignments?.length ? <div className="space-y-3">{data.assignments.map((a: Row) => <div key={a.id} className="rounded-xl bg-slate-50 p-3"><p className="font-semibold">{a.patient_name}</p><p className="text-sm text-slate-500">Assigned doctor: {a.doctor_name}</p></div>)}</div> : <Empty text="No doctor–patient assignments yet." />}</div>
          </section>}
          {active === 'System & Audit' && <section className="space-y-5">
            <div><h2 className="text-xl font-bold">System monitoring & audit</h2><p className="text-sm text-slate-500">Operational counts and the latest security-sensitive actions.</p></div>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <Card title="Total users" value={data.system?.users ?? '—'} note="Patients, doctors and administrators" icon={Users} />
              <Card title="Pending accounts" value={data.system?.pending_accounts ?? '—'} note="Awaiting approval" icon={AlertTriangle} />
              <Card title="Medical records" value={data.system?.medical_records ?? '—'} note="Uploaded and extracted records" icon={FileText} />
              <Card title="Audit events" value={data.system?.audit_events ?? '—'} note="Latest 100 shown below" icon={ShieldCheck} />
            </div>
            <div className={styles.panel}><h3 className="mb-4 font-bold">Recent audit log</h3>{data.auditLogs?.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-400"><tr><th className="py-3">Time</th><th>Actor</th><th>Action</th><th>Target</th></tr></thead><tbody>{data.auditLogs.map((log: Row) => <tr key={log.id} className="border-t border-slate-100"><td className="py-3 text-xs">{log.created_at}</td><td>{log.actor_name || 'System'} <span className="text-xs text-slate-400">{log.actor_role || ''}</span></td><td>{log.action}</td><td>{log.target_type || '—'} {log.target_id ?? ''}</td></tr>)}</tbody></table></div> : <Empty text="No audit events recorded." />}</div>
          </section>}
        </>}

        {user.role === 'doctor' && <>
          {active === 'Overview' && <section className="space-y-6"><div><p className="text-sm text-slate-500">Clinical workspace</p><h2 className="mt-1 text-2xl font-bold">Welcome, Dr. {user.full_name}</h2><p className="mt-1 text-sm text-slate-500">Review assigned patients and medication safety assessments.</p></div><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><Card title="Assigned patients" value={data.dashboard?.assigned_patients ?? '—'} note="Patients under your care" icon={Users} /><Card title="Medical records" value={data.dashboard?.medical_records ?? '—'} note="Records in assigned caseload" icon={FileText} /><Card title="Pending reviews" value={data.dashboard?.pending_reviews ?? '—'} note="Records awaiting review" icon={AlertTriangle} /><Card title="Medication assessments" value={data.dashboard?.medication_assessments ?? '—'} note="Saved safety assessments" icon={ShieldCheck} /></div><div className={styles.panel}><h3 className="mb-3 font-bold">Your assigned patients</h3>{data.patients?.length ? data.patients.slice(0, 5).map((p: Row) => <div key={p.id} className="border-t border-slate-100 py-3"><p className="font-semibold">{p.full_name}</p><p className="text-xs text-slate-500">{p.email} · {p.allergies ? 'Allergies recorded' : 'Allergies not recorded'}</p></div>) : <Empty text="No patients have been assigned to your account yet." />}</div></section>}
          {active === 'My Patients' && <section className={styles.panel}><h2 className="mb-4 text-xl font-bold">My assigned patients</h2>{data.patients?.length ? <div className="grid gap-3 md:grid-cols-2">{data.patients.map((p: Row) => <div key={p.id} className="rounded-xl border border-slate-200 p-4"><p className="font-bold">{p.full_name}</p><p className="text-sm text-slate-500">{p.email}</p><p className="mt-2 text-xs text-slate-500">DOB: {p.date_of_birth || 'Not recorded'} · Allergies: {p.allergies || 'Not recorded'}</p><button className={styles.secondary + ' mt-3'} onClick={() => { setSelectedPatient(String(p.id)); setActive('AI Medication Safety') }}>Assess medication safety</button></div>)}</div> : <Empty text="No assigned patients found." />}</section>}
          {active === 'Medical Records' && <section className="space-y-4"><h2 className="text-xl font-bold">Assigned patient records</h2>{data.recordGroups?.length ? data.recordGroups.map(group => <div className={styles.panel} key={group.patient.id}><h3 className="mb-3 font-bold">{group.patient.full_name}</h3>{group.records.length ? group.records.map((r: Row) => <div key={r.id} className="flex flex-col gap-2 border-t border-slate-100 py-3 sm:flex-row sm:items-center"><div className="min-w-0 flex-1"><p className="text-sm font-semibold">{r.filename}</p><p className="text-xs text-slate-500">{r.record_type} · {r.created_at}</p><div className="mt-2 flex flex-wrap gap-2">{r.has_original_file ? <a className={styles.secondary} href={"/api/doctor/records/" + r.id + "/document"} target="_blank" rel="noreferrer">Open document</a> : <span className="self-center text-xs text-rose-600">Original unavailable — patient must re-upload</span>}<button disabled={busy} className={styles.secondary} onClick={() => reviewRecord(r.id!, "reviewed")}>Mark reviewed</button><button disabled={busy} className={styles.secondary} onClick={() => reviewRecord(r.id!, "requires_follow_up")}>Requires follow-up</button></div></div><span className="rounded-full bg-amber-50 px-3 py-1 text-xs text-amber-800">{r.review_status}</span></div>) : <p className="text-sm text-slate-500">No records uploaded.</p>}</div>) : <Empty text="No patient records are available." />}</section>}
          {active === 'AI Medication Safety' && <section className="grid gap-5 xl:grid-cols-2"><form onSubmit={submitAssessment} className={styles.panel}><div className="mb-4 flex items-center gap-2"><ShieldCheck className="text-teal-700" /><h2 className="text-xl font-bold">Prescription safety assessment</h2></div><p className="mb-4 text-sm text-slate-500">The system combines the patient's previously extracted medicines with the new medicines you enter.</p><label className={styles.label}>Assigned patient</label><select required value={selectedPatient} onChange={e => setSelectedPatient(e.target.value)} className={styles.input}><option value="">Select patient</option>{(data.patients || []).map((p: Row) => <option key={p.id} value={p.id}>{p.full_name} · ID {p.id}</option>)}</select><label className={styles.label + ' mt-4'}>Newly prescribed medicines (comma-separated)</label><textarea required rows={5} value={medicines} onChange={e => setMedicines(e.target.value)} className={styles.input} placeholder="Example: medicine A, medicine B" /><button disabled={busy} className={styles.button + ' mt-4'}><Activity size={16} />Run assessment</button></form><div className={styles.panel}><h3 className="mb-3 font-bold">Assessment output</h3>{assessment !== null ? <><p className="mb-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Clinical review required. Verify patient history, medicines and evidence before prescribing.</p><AssessmentVisual value={assessment} /><JsonPanel value={assessment} /></> : <Empty text="Run an assessment to see interaction findings, evidence and visualization data here." />}</div></section>}
          {active === 'Clinical AI' && <section className={styles.panel + ' flex min-h-[70vh] flex-col'}><div className="mb-4 flex items-center gap-3 border-b border-slate-100 pb-4"><div className="rounded-xl bg-teal-50 p-3 text-teal-800"><Bot size={22} /></div><div><h2 className="font-bold">Clinical decision-support assistant</h2><p className="text-xs text-slate-500">Grounded in the selected patient’s authorized records</p></div></div><label className={styles.label}>Assigned patient</label><select required value={selectedPatient} onChange={e => setSelectedPatient(e.target.value)} className={styles.input}><option value="">Select patient</option>{(data.patients || []).map((p: Row) => <option key={p.id} value={p.id}>{p.full_name} · ID {p.id}</option>)}</select><div className="flex-1 space-y-3 overflow-y-auto py-3">{doctorMessages.map((m, i) => <div key={i} className={`max-w-[90%] rounded-2xl p-4 text-sm leading-6 ${m.role === 'user' ? 'ml-auto bg-teal-700 text-white' : 'bg-slate-100 text-slate-700'}`}>{m.text}</div>)}</div><form onSubmit={askDoctorAssistant} className="mt-4 flex gap-2 border-t border-slate-100 pt-4"><input value={doctorQuestion} onChange={e => setDoctorQuestion(e.target.value)} className={styles.input} placeholder="Ask for a clinical summary, interaction evidence, allergies or missing information…" /><button disabled={busy || !doctorQuestion.trim() || !selectedPatient} className={styles.button} aria-label="Send doctor question"><Send size={17} /></button></form><p className="mt-3 text-xs text-slate-400">This assistant explains authorized patient records and saved evidence. It does not diagnose, prescribe or discontinue medicines.</p></section>}
        </>}

        {user.role === 'patient' && <>
          {active === 'Overview' && <section className="space-y-6"><div><p className="text-sm text-slate-500">Your personal health workspace</p><h2 className="mt-1 text-2xl font-bold">Hello, {user.full_name}</h2><p className="mt-1 text-sm text-slate-500">Your records and medication information in one secure place.</p></div><div className="grid gap-4 sm:grid-cols-3"><Card title="Medical records" value={data.records?.length || 0} note="Uploaded documents" icon={FileText} /><Card title="Medication assessments" value={data.assessments?.length || 0} note="Saved AI assessments" icon={ShieldCheck} /><Card title="Latest review status" value={latestAssessment?.clinical_review_required ? 'Review' : latestAssessment ? 'Saved' : '—'} note="Confirm findings with your clinician" icon={AlertTriangle} /></div><div className="grid gap-5 xl:grid-cols-2"><div className={styles.panel}><h3 className="mb-3 font-bold">Medical profile</h3><p className="text-sm text-slate-600">Date of birth: {data.profile?.date_of_birth || 'Not recorded'}</p><p className="mt-2 text-sm text-slate-600">Allergies: {data.profile?.allergies || 'Not recorded'}</p><p className="mt-2 text-sm text-slate-600">Medical history: {data.profile?.medical_history || 'Not recorded'}</p><button className={styles.secondary + ' mt-4'} onClick={() => setActive('My Profile')}>Update profile</button></div><div className={styles.panel}><h3 className="mb-3 font-bold">AI health assistant</h3><p className="text-sm text-slate-500">Ask about information already saved in your record, medication findings or recorded allergies.</p><button className={styles.button + ' mt-4'} onClick={() => setActive('AI Assistant')}>Open AI assistant <Send size={15} /></button></div></div>{data.labTrends?.length ? <LaboratoryTrendChart values={data.labTrends} /> : null}</section>}
          {active === 'My Records' && <section className="space-y-5"><div className={styles.panel}><h2 className="mb-2 text-xl font-bold">Upload a medical document</h2><p className="mb-4 text-sm text-slate-500">Upload a prescription, discharge summary or medical report as PDF, DOCX or image. Extracted information is saved for clinician review.</p><form onSubmit={uploadDocument} className="flex flex-col gap-3 sm:flex-row sm:items-center"><input name="file" type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,.webp" required className="min-w-0 flex-1 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-teal-50 file:px-3 file:py-2 file:font-semibold file:text-teal-800" /><button disabled={busy} className={styles.button}><Upload size={16} />Analyze & save</button></form></div><div className={styles.panel}><h2 className="mb-4 text-xl font-bold">Your medical records</h2>{data.records?.length ? data.records.map((r: Row) => <div key={r.id} className="flex items-center gap-3 border-t border-slate-100 py-3"><FileText className="text-teal-700" /><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{String(r.filename || '')}</p><p className="text-xs text-slate-500">{String(r.record_type || '')} · {String(r.created_at || '')}</p></div><button className={styles.secondary} onClick={() => void openRecord(r.id!)}>Review extraction</button><span className="rounded-full bg-amber-50 px-2.5 py-1 text-xs text-amber-800">{String(r.review_status || '')}</span></div>) : <Empty text="No documents uploaded yet. Upload your first medical document above." />}</div>{recordDetails && <div className={styles.panel}><div className="mb-4 flex items-center justify-between gap-3"><div><h3 className="font-bold">{recordDetails.filename}</h3><p className="text-xs text-slate-500">Compare this text with the original document before confirming.</p></div><button disabled={busy} className={styles.button} onClick={() => void verifyRecord(recordDetails.id!)}>Mark extraction reviewed</button></div><h4 className="mb-2 text-sm font-semibold">Exact extracted text</h4><pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-xl bg-slate-950 p-4 text-xs leading-5 text-slate-100">{recordDetails.extracted_text || 'No text was extracted.'}</pre><h4 className="mb-2 mt-4 text-sm font-semibold">Structured extraction</h4><JsonPanel value={recordDetails.structured_data} /></div>}{assessment !== null && <div className={styles.panel}><h3 className="mb-3 font-bold">Latest document analysis</h3><AssessmentVisual value={assessment} /><JsonPanel value={assessment} /></div>}</section>}
          {active === 'My Profile' && <form onSubmit={saveProfile} className={styles.panel + ' max-w-2xl'}><h2 className="mb-5 text-xl font-bold">Personal medical profile</h2><label className={styles.label}>Date of birth</label><input type="date" value={profileForm.date_of_birth} onChange={e => setProfileForm({ ...profileForm, date_of_birth: e.target.value })} className={styles.input} /><label className={styles.label + ' mt-4'}>Known allergies</label><textarea rows={3} value={profileForm.allergies} onChange={e => setProfileForm({ ...profileForm, allergies: e.target.value })} className={styles.input} placeholder="List known allergies, separated by commas. Write 'Unknown' if unsure." /><label className={styles.label + ' mt-4'}>Medical history</label><textarea rows={5} value={profileForm.medical_history} onChange={e => setProfileForm({ ...profileForm, medical_history: e.target.value })} className={styles.input} placeholder="Relevant conditions and medical history" /><button disabled={busy} className={styles.button + ' mt-5'}>Save medical profile</button></form>}
          {active === 'AI Assistant' && <section className={styles.panel + ' flex min-h-[70vh] flex-col'}><div className="mb-4 flex items-center gap-3 border-b border-slate-100 pb-4"><div className="rounded-xl bg-teal-50 p-3 text-teal-800"><Bot size={22} /></div><div><h2 className="font-bold">MediGuard AI Assistant</h2><p className="text-xs text-slate-500">Patient-record-aware medication safety assistant</p></div></div><div className="flex-1 space-y-3 overflow-y-auto py-3">{messages.map((m, i) => <div key={i} className={`max-w-[90%] rounded-2xl p-4 text-sm leading-6 ${m.role === 'user' ? 'ml-auto bg-teal-700 text-white' : 'bg-slate-100 text-slate-700'}`}>{m.text}</div>)}</div><form onSubmit={askAssistant} className="mt-4 flex gap-2 border-t border-slate-100 pt-4"><input value={question} onChange={e => setQuestion(e.target.value)} className={styles.input} placeholder="Ask about medicines, interactions, recorded doses, allergies or documented conditions…" /><button disabled={busy || !question.trim()} className={styles.button} aria-label="Send question"><Send size={17} /></button></form><p className="mt-3 text-xs text-slate-400">This assistant explains saved records and interaction findings; it does not diagnose, prescribe, select medicines or confirm a dose. Seek urgent medical care for emergencies.</p></section>}
        </>}
        <footer className="border-t border-slate-200 pt-4 text-center text-xs text-slate-400">HN-MediGuard · AI-assisted medical management · Clinical findings require qualified healthcare professional review.</footer>
      </div>
    </main>
  </div>
}
