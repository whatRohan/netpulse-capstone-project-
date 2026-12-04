import { useEffect, useState } from 'react'
import { AlertTriangle, BarChart3 } from 'lucide-react'
import { getAnalytics, type DeviceAnalytics } from './api'

function Analytics() {
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    getAnalytics(controller.signal).then(setAnalytics).catch(() => {
      if (!controller.signal.aborted) setError(true)
    })
    return () => controller.abort()
  }, [attempt])

  if (error) return <section className="analytics-section"><div className="state-message error" role="alert"><strong>Unable to load analytics</strong><span>Check the API connection and try again.</span><button type="button" onClick={() => { setError(false); setAttempt((value) => value + 1) }}>Try again</button></div></section>
  if (!analytics) return <section className="analytics-section"><div className="state-message" role="status">Loading analytics...</div></section>

  const maxDevices = Math.max(1, ...analytics.by_type.map((group) => group.total))
  return (
    <section className="analytics-section" aria-labelledby="analytics-title">
      <div className="analytics-title"><div><p className="eyebrow">NETWORK / INSIGHTS</p><h2 id="analytics-title">Analytics overview</h2></div><span className="analytics-note">ALL DEVICES</span></div>
      <div className="analytics-grid">
        <div className="analytics-panel distribution">
          <div className="panel-heading"><div><h3>Device analytics</h3><p>Device status by type</p></div><BarChart3 size={19} aria-hidden="true" /></div>
          {analytics.by_type.length === 0 ? <p className="analytics-empty">No devices to analyze.</p> : <div className="bar-list">{analytics.by_type.map((group) => <div className="bar-row" key={group.device_type}><div className="bar-label"><span>{group.device_type}</span><strong>{group.total}</strong></div><div className="bar-track" role="img" aria-label={`${group.device_type}: ${group.online} online, ${group.offline} offline`}><span className="bar-online" style={{ width: `${group.online / maxDevices * 100}%` }} /><span className="bar-offline" style={{ width: `${group.offline / maxDevices * 100}%` }} /></div><div className="bar-values"><span>{group.online} online</span><span>{group.offline} offline</span></div></div>)}</div>}
          <div className="bar-legend"><span><i className="legend-online" /> Online</span><span><i className="legend-offline" /> Offline</span></div>
        </div>
        <div className="analytics-panel alert-panel">
          <div className="panel-heading"><div><h3>Alert analytics</h3><p>Recorded device alerts</p></div><AlertTriangle size={19} aria-hidden="true" /></div>
          <div className="alert-totals"><div><strong>{analytics.total_alerts}</strong><span>Total alerts</span></div><div><strong>{analytics.repeated_alert_devices.length}</strong><span>Repeated-alert devices</span></div></div>
          <h4>Repeated alerts</h4>
          {analytics.repeated_alert_devices.length === 0 ? <p className="analytics-empty">No devices with repeated alerts.</p> : <div className="repeated-scroll"><table className="repeated-table"><thead><tr><th>Device</th><th>ID</th><th>Alerts</th></tr></thead><tbody>{analytics.repeated_alert_devices.map((device) => <tr key={device.device_id}><td className="device-name">{device.name}</td><td className="device-id">{device.device_id}</td><td>{device.alert_count}</td></tr>)}</tbody></table></div>}
        </div>
      </div>
      <div className="latest-heading"><h3>Latest alerts</h3><span>Most recent per device</span></div>
      {analytics.latest_alerts.length === 0 ? <p className="latest-empty">No alerts recorded.</p> : <div className="latest-grid">{analytics.latest_alerts.map((alert) => <article className="latest-alert" key={alert.id}><div className="latest-top"><span className="alert-marker"><AlertTriangle size={15} aria-hidden="true" /></span><time dateTime={alert.timestamp}>{new Date(alert.timestamp.endsWith('Z') || /[+-]\d\d:\d\d$/.test(alert.timestamp) ? alert.timestamp : `${alert.timestamp}Z`).toLocaleString()}</time></div><strong>{alert.name}</strong><p>{alert.message}</p><span className="alert-device-id">{alert.device_id}</span></article>)}</div>}
    </section>
  )
}

export default Analytics