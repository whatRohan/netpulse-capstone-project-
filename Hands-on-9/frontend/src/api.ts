export type Device = {
  device_id: string
  name: string
  device_type: string
  ip_address: string
  status: 'online' | 'offline'
}

export type DeviceCreate = Omit<Device, 'status'>

export type DeviceAnalytics = {
  total_devices: number
  online_devices: number
  offline_devices: number
  by_type: { device_type: string; total: number; online: number; offline: number }[]
  total_alerts: number
  alerts_by_device: { device_id: string; name: string; alert_count: number }[]
  repeated_alert_devices: { device_id: string; name: string; alert_count: number }[]
  latest_alerts: { id: number; device_id: string; name: string; message: string; timestamp: string }[]
}

export type User = {
  id: number
  username: string
  role: 'admin' | 'viewer'
  is_active: boolean
  created_at: string
}

let accessToken: string | null = null
let sessionVersion = 0

export function setAccessToken(token: string | null) {
  accessToken = token
  sessionVersion += 1
}

export async function apiRequest<Result>(path: string, options: RequestInit = {}, authenticated = true): Promise<Result> {
  if (!/^\/(auth|devices|analytics|alerts)(\/|\?|$)/.test(path)) throw new Error('Invalid API route')
  const version = sessionVersion
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (authenticated && accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  const response = await fetch(path, { ...options, headers, redirect: 'error', cache: 'no-store', credentials: 'omit' })
  if (authenticated && version !== sessionVersion) throw new DOMException('Session changed', 'AbortError')
  if (response.status === 401) {
    if (authenticated) window.dispatchEvent(new Event('netpulse:unauthorized'))
    throw new Error(authenticated ? 'Your session has ended. Please sign in again.' : 'Invalid username or password.')
  }
  if (response.status === 403) throw new Error('You do not have permission to perform this action.')
  if (response.status === 422) throw new Error('Check the entered values and try again.')
  if (response.status === 409) throw new Error('A device with this ID already exists.')
  if (!response.ok) throw new Error('The request could not be completed. Please try again.')
  const result = await response.json() as Result
  if (authenticated && version !== sessionVersion) throw new DOMException('Session changed', 'AbortError')
  return result
}

export async function getAnalytics(signal: AbortSignal): Promise<DeviceAnalytics> {
  return apiRequest('/analytics/devices', { signal })
}

export async function listDevices(params: URLSearchParams, signal: AbortSignal): Promise<Device[]> {
  const query = params.toString()
  return apiRequest(`/devices${query ? `?${query}` : ''}`, { signal })
}

export async function createDevice(device: DeviceCreate): Promise<Device> {
  return apiRequest('/devices', { method: 'POST', body: JSON.stringify(device) })
}

export async function updateDeviceStatus(deviceId: string, status: Device['status']): Promise<Device> {
  return apiRequest(`/devices/${encodeURIComponent(deviceId)}/status`, {
    method: 'PATCH', body: JSON.stringify({ status }),
  })
}