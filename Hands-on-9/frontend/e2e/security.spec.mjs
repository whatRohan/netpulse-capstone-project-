import { test, expect } from '@playwright/test'
import { readFileSync, writeFileSync } from 'node:fs'
import { parseEnv } from 'node:util'
import { fileURLToPath, pathToFileURL } from 'node:url'
import path from 'node:path'

const root = fileURLToPath(new URL('../../', import.meta.url))
const evidence = path.join(root, 'evidence')
const credentials = parseEnv(readFileSync(path.join(root, '.env'), 'utf8'))
const expectedDeviceCount = JSON.parse(readFileSync(path.join(evidence, 'verification.json'), 'utf8')).database_counts.devices
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character])

test('secure admin and viewer journeys with real evidence', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  const protectedRequests = []
  page.on('request', (request) => {
    if (/\/(devices|analytics|alerts)(\/|\?|$)/.test(new URL(request.url()).pathname)) protectedRequests.push(request.url())
  })
  const checks = []
  async function screenshot(name) {
    await page.screenshot({ path: path.join(evidence, name), fullPage: true, animations: 'disabled' })
  }
  async function login(username) {
    await page.getByLabel('Username', { exact: true }).fill(username)
    await page.getByLabel('Password', { exact: true }).fill(credentials[`DEMO_${username.toUpperCase()}_PASSWORD`])
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Device inventory' })).toBeVisible()
    await expect(page.locator('.inventory tbody tr').first()).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Device analytics', exact: true })).toBeVisible()
  }
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByLabel('Password', { exact: true })).toHaveAttribute('type', 'password')
  await page.getByRole('button', { name: 'Show password' }).click()
  await expect(page.getByLabel('Password', { exact: true })).toHaveAttribute('type', 'text')
  await page.getByRole('button', { name: 'Hide password' }).click()
  await screenshot('01-login-desktop.png')
  expect(protectedRequests).toHaveLength(0)
  checks.push('Unauthenticated page issues no protected data requests; password visibility toggle works')

  await login('admin')
  await expect(page.locator('.role-badge')).toHaveText('admin')
  await expect(page.getByRole('button', { name: 'Add device' })).toBeVisible()
  expect(await page.locator('.status-select').count()).toBe(expectedDeviceCount)
  await screenshot('02-admin-dashboard.png')
  await page.getByRole('button', { name: 'Add device' }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await screenshot('03-admin-device-form.png')
  await page.getByRole('button', { name: 'Close form' }).click()
  checks.push('Admin login/profile succeeds; registration dialog and status controls are available')

  const firstName = await page.locator('.inventory .device-name').first().textContent()
  await page.getByRole('searchbox', { name: 'Search devices' }).fill(firstName)
  await expect(page.locator('.inventory tbody tr').first()).toContainText(firstName)
  await page.getByRole('button', { name: 'Clear filters' }).click()
  await expect(page.locator('.inventory tbody tr')).toHaveCount(expectedDeviceCount)
  checks.push('Inventory search and filter reset remain functional')
  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.locator('.inventory')).toHaveCount(0)
  checks.push('Logout unmounts and clears dashboard data')

  await login('viewer')
  await expect(page.locator('.role-badge')).toHaveText('viewer')
  await expect(page.getByRole('button', { name: 'Add device' })).toHaveCount(0)
  await expect(page.locator('.status-select')).toHaveCount(0)
  await screenshot('04-viewer-dashboard.png')
  const permissionError = await page.evaluate(async () => {
    const api = await import('/src/api.ts')
    try { await api.createDevice({ device_id: 'DENIED', name: 'Denied', device_type: 'router', ip_address: '10.0.0.1' }) }
    catch (error) { return error.message }
    return 'Unexpected success'
  })
  expect(permissionError).toContain('permission')
  await expect(page.getByRole('heading', { name: 'Device inventory' })).toBeVisible()
  checks.push('Viewer has no write controls; server denies writes with 403 without logging the viewer out')

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.getByRole('heading', { name: 'Device inventory' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  const brand = await page.locator('.brand').boundingBox()
  const session = await page.locator('.session-controls').boundingBox()
  expect(brand.x + brand.width).toBeLessThanOrEqual(session.x)
  await screenshot('05-viewer-mobile.png')
  checks.push('390px mobile dashboard has no page overflow or overlapping header controls')
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByLabel('Password', { exact: true })).toHaveValue('')
  await screenshot('06-login-mobile.png')
  checks.push('Refresh discards the in-memory token and requires login again')

  await page.setViewportSize({ width: 1440, height: 1000 })
  await login('admin')
  await page.route('**/analytics/devices', (route) => route.fulfill({ status: 401, contentType: 'application/json', body: '{"detail":"Invalid credentials or access token"}' }))
  await page.getByRole('button', { name: 'Refresh', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await page.unroute('**/analytics/devices')
  checks.push('401 from a protected API request returns the app to login')
  expect(await page.evaluate(() => Object.keys(localStorage).length + Object.keys(sessionStorage).length)).toBe(0)
  expect(await page.context().cookies()).toHaveLength(0)
  expect(pageErrors).toEqual([])
  checks.push('No tokens in web storage/cookies; no uncaught browser errors')

  const browserReport = { checked_at: new Date().toISOString(), checks, uncaught_errors: pageErrors }
  writeFileSync(path.join(evidence, 'browser-checks.json'), JSON.stringify(browserReport, null, 2) + '\n')
  const verification = JSON.parse(readFileSync(path.join(evidence, 'verification.json'), 'utf8'))
  const sections = [
    ['Live API and database verification', JSON.stringify(verification, null, 2)],
    ['Seed run 1', readFileSync(path.join(evidence, 'seed-first.txt'), 'utf8')],
    ['Seed run 2 (idempotency)', readFileSync(path.join(evidence, 'seed-second.txt'), 'utf8')],
    ['Backend tests', readFileSync(path.join(evidence, 'pytest-output.txt'), 'utf8')],
    ['Frontend production build', readFileSync(path.join(evidence, 'build-output.txt'), 'utf8')],
    ['Browser checks', checks.join('\n')],
  ]
  const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NetPulse Hands-on 9 Verification</title><style>body{margin:0;padding:40px;font:15px sans-serif;color:#173c42;background:#f3f7f8}main{max-width:1000px;margin:auto}h1{font-size:28px}h2{font-size:18px;border-bottom:1px solid #c9dadd;padding-bottom:12px;margin-top:30px}pre{padding:18px;background:white;border:1px solid #c9dadd;border-radius:4px;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55;font-size:12px}.stamp{color:#536e76}</style><main><h1>NetPulse / Hands-on 9</h1><p class="stamp">Actual local verification evidence | ${escapeHtml(browserReport.checked_at)}</p>${sections.map(([title, body]) => `<section><h2>${escapeHtml(title)}</h2><pre>${escapeHtml(body)}</pre></section>`).join('')}</main></html>`
  const reportPath = path.join(evidence, 'verification-report.html')
  writeFileSync(reportPath, html)
  await page.goto(pathToFileURL(reportPath).href)
  await screenshot('07-verification-results.png')
})