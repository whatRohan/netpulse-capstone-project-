import { useEffect, useRef, useState, type FormEvent } from 'react'
import { X } from 'lucide-react'
import { createDevice } from './api'

type Props = { onClose: () => void; onCreated: (name: string) => void }

function DeviceForm({ onClose, onCreated }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const dialog = dialogRef.current
    dialog?.showModal()
    return () => dialog?.close()
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const device = {
      device_id: String(form.get('device_id')).trim(),
      name: String(form.get('name')).trim(),
      device_type: String(form.get('device_type')),
      ip_address: String(form.get('ip_address')).trim(),
    }
    if (!device.device_id || !device.name || !device.device_type || !device.ip_address) {
      setError('All fields are required.')
      return
    }
    setError('')
    setSubmitting(true)
    try {
      await createDevice(device)
      onCreated(device.name)
    } catch (reason) {
      setError(reason instanceof TypeError ? 'Cannot connect to the API. Please try again.' : reason instanceof Error ? reason.message : 'Unable to register the device.')
      setSubmitting(false)
    }
  }

  return (
    <dialog ref={dialogRef} className="device-dialog" aria-labelledby="form-title" onCancel={(event) => { event.preventDefault(); if (!submitting) onClose() }}>
      <div className="dialog-heading"><div><p className="eyebrow">INVENTORY / NEW DEVICE</p><h2 id="form-title">Add device</h2></div><button className="icon-button" type="button" onClick={onClose} disabled={submitting} aria-label="Close form" title="Close"><X size={19} /></button></div>
      <form onSubmit={submit}>
        <label>Device ID<input name="device_id" required maxLength={64} pattern="[A-Za-z0-9_-]+" title="Use letters, numbers, underscores, or hyphens" placeholder="RTR-106" autoFocus /></label>
        <label>Device name<input name="name" required maxLength={120} placeholder="Chennai-Edge-Router" /></label>
        <label>Device type<select name="device_type" required defaultValue=""><option value="" disabled>Select device type</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
        <label>IP address<input name="ip_address" required maxLength={45} placeholder="192.168.80.10" /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="dialog-actions"><button className="refresh-button" type="button" onClick={onClose} disabled={submitting}>Cancel</button><button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Adding...' : 'Add device'}</button></div>
      </form>
    </dialog>
  )
}

export default DeviceForm