import { useEffect, useState } from 'react'
import { Activity, CircleCheck, CircleMinus, LogOut, Network, Plus, RefreshCw, Search, Server, ShieldCheck } from 'lucide-react'
import DeviceForm from './DeviceForm'
import Analytics from './Analytics'
import { listDevices, updateDeviceStatus, type Device } from './api'
import { useAuth } from './auth-context'
import LoginPage from './LoginPage'
import './App.css'

type LoadState = 'loading' | 'ready' | 'error'

function App() {
  const { user } = useAuth()
  return user ? <Dashboard key={user.id} /> : <LoginPage />
}

function Dashboard() {
  const { user, logout } = useAuth()
  const [devices, setDevices] = useState<Device[]>([])
  const [allDevices, setAllDevices] = useState<Device[] | null>(null)
  const [state, setState] = useState<LoadState>('loading')
  const [attempt, setAttempt] = useState(0)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [deviceType, setDeviceType] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [success, setSuccess] = useState('')
  const [writeError, setWriteError] = useState('')
  const [updating, setUpdating] = useState<string | null>(null)

  async function changeStatus(device: Device, nextStatus: Device['status']) {
    setUpdating(device.device_id)
    setWriteError('')
    try {
      await updateDeviceStatus(device.device_id, nextStatus)
      refresh()
    } catch (reason) {
      setWriteError(reason instanceof Error ? reason.message : 'Unable to change status.')
    } finally {
      setUpdating(null)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    listDevices(new URLSearchParams(), controller.signal)
      .then(setAllDevices)
      .catch(() => { if (!controller.signal.aborted) setAllDevices(null) })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (status) params.set('status', status)
    if (deviceType) params.set('device_type', deviceType)
    const timer = window.setTimeout(() => listDevices(params, controller.signal)
      .then((data) => {
        setDevices(data)
        setState('ready')
      })
      .catch(() => {
        if (!controller.signal.aborted) setState('error')
      }), 200)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [attempt, search, status, deviceType])

  const online = allDevices?.filter((device) => device.status === 'online').length
  const offline = allDevices?.filter((device) => device.status === 'offline').length
  const hasFilters = Boolean(search.trim() || status || deviceType)

  function refresh() {
    setState('loading')
    setAttempt((previous) => previous + 1)
  }

  function clearFilters() {
    if (!search && !status && !deviceType) return
    setState('loading')
    setSearch('')
    setStatus('')
    setDeviceType('')
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand"><span className="brand-icon"><Activity size={21} /></span><span>NetPulse</span></div>
        <div className="session-controls"><span className="session-user">{user?.username}</span><span className={`role-badge ${user?.role}`}><ShieldCheck size={13} aria-hidden="true" />{user?.role}</span><button className="icon-button" type="button" title="Log out" aria-label="Log out" onClick={logout}><LogOut size={18} /></button></div>
      </header>
      <main className="workspace">
        <div className="page-heading">
          <div><p className="eyebrow">OVERVIEW / INVENTORY</p><h1>Device inventory</h1><p className="subtitle">A current view of your network devices.</p></div>
          <div className="heading-actions"><button className="refresh-button" type="button" onClick={refresh} disabled={state === 'loading'} title="Refresh inventory"><RefreshCw size={16} aria-hidden="true" /> Refresh</button>{user?.role === 'admin' && <button className="primary-button" type="button" onClick={() => { setSuccess(''); setShowForm(true) }}><Plus size={16} aria-hidden="true" /> Add device</button>}</div>
        </div>
        {success && <p className="success-message" role="status">{success} was added successfully.</p>}
        {writeError && <p className="form-error" role="alert">{writeError}</p>}

        <section className="metrics" aria-label="Device summary">
          <div className="metric"><div className="metric-heading"><span>Total devices</span><span className="metric-icon total"><Network size={18} /></span></div><strong>{allDevices?.length ?? '—'}</strong><span className="metric-caption">In your inventory</span></div>
          <div className="metric"><div className="metric-heading"><span>Online devices</span><span className="metric-icon online"><CircleCheck size={18} /></span></div><strong>{online ?? '—'}</strong><span className="metric-caption">Currently online</span></div>
          <div className="metric"><div className="metric-heading"><span>Offline devices</span><span className="metric-icon offline"><CircleMinus size={18} /></span></div><strong>{offline ?? '—'}</strong><span className="metric-caption">Currently offline</span></div>
        </section>

        <Analytics key={attempt} />
        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading"><div><h2 id="inventory-title">All devices</h2><p>Registered network equipment</p></div>{state === 'ready' && <span className="record-count">{devices.length} {devices.length === 1 ? 'device' : 'devices'}</span>}</div>
          <div className="filters" aria-label="Inventory filters">
            <label className="search-control"><span className="sr-only">Search devices</span><Search size={16} aria-hidden="true" /><input type="search" placeholder="Search devices" value={search} onChange={(event) => { setState('loading'); setSearch(event.target.value) }} /></label>
            <label><span className="sr-only">Status</span><select value={status} onChange={(event) => { setState('loading'); setStatus(event.target.value) }}><option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
            <label><span className="sr-only">Device type</span><select value={deviceType} onChange={(event) => { setState('loading'); setDeviceType(event.target.value) }}><option value="">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
            <button type="button" className="clear-button" onClick={clearFilters} disabled={!hasFilters}>Clear filters</button>
          </div>
          {state === 'loading' && <div className="state-message" role="status">Loading devices...</div>}
          {state === 'error' && <div className="state-message error" role="alert"><strong>Unable to load devices</strong><span>Check that the API is running, then try again.</span><button type="button" onClick={refresh}>Try again</button></div>}
          {state === 'ready' && devices.length === 0 && <div className="state-message"><Server size={24} aria-hidden="true" /><strong>No devices found</strong><span>{hasFilters ? 'No devices match your filters.' : 'Your inventory is empty.'}</span></div>}
          {state === 'ready' && devices.length > 0 && <div className="table-scroll"><table><thead><tr><th>Device</th><th>ID</th><th>Type</th><th>IP address</th><th>Status</th></tr></thead><tbody>{devices.map((device) => <tr key={device.device_id}><td><span className="device-name">{device.name}</span></td><td className="device-id">{device.device_id}</td><td className="device-type">{device.device_type}</td><td className="ip-address">{device.ip_address}</td><td>{user?.role === 'admin' ? <select className="status-select" aria-label={`Status for ${device.name}`} value={device.status} disabled={updating !== null} onChange={(event) => void changeStatus(device, event.target.value as Device['status'])}><option value="online">Online</option><option value="offline">Offline</option></select> : <span className={`status ${device.status}`}><span className="status-dot" />{device.status}</span>}</td></tr>)}</tbody></table></div>}
        </section>
        <footer>NETPULSE <span> / </span> NETWORK INVENTORY</footer>
      </main>
      {showForm && user?.role === 'admin' && <DeviceForm onClose={() => setShowForm(false)} onCreated={(name) => { setShowForm(false); setSuccess(name); refresh() }} />}
    </div>
  )
}

export default App