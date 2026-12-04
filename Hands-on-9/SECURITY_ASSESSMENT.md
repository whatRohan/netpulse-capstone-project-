# NetPulse Hands-on 9 Security Assessment

## Scope And Evidence

Assessed the actual Hands-on 7 FastAPI/SQLAlchemy/React source, not a hypothetical starter. The original source had 14 passing tests and a successful frontend build. Its SQLite database contained 17 devices, 4 alerts and no users table. A separate Desktop copy and pre-security database backup were created before changing the schema. Hands-on 8/Django was not modified.

## Findings And Controls

| Area | Baseline classification | Evidence and final state |
| --- | --- | --- |
| Authentication | Confirmed issue | All data routes were callable anonymously. Argon2id login, 30-minute HS256 JWTs, required claims and active-user lookup now protect them. Health/login/docs remain public. |
| Authorization | Confirmed issue | Anonymous registration/status writes and unconditional React write controls existed. FastAPI now requires the current database role to be admin; viewer writes are 403. React mirrors these permissions. |
| User storage | Confirmed missing capability | Added a unique indexed username, hash-only password storage, constrained admin/viewer role, active flag and UTC-created timestamp. Response schemas exclude hashes. Existing tables were not replaced. |
| Validation | Already protected for device input; confirmed credential-error risk when adding login | Device IDs, lengths, blank values, status and IP formats already had Pydantic checks. Login has bounded username/password fields. Validation responses omit input and error context, preventing submitted credentials from being echoed. |
| SQL queries | Already protected in inspected paths | Repositories use SQLAlchemy expression APIs and bound parameters, not string-built user queries. `icontains(..., autoescape=True)` safely handles search wildcards. Injection-like search input is regression-tested. Verification scripts interpolate only fixed internal table names, never user input. |
| XSS | Already protected in inspected components | Device names and alerts use React text interpolation. No unsafe HTML injection API is used. New login/profile/error rendering follows the same approach. This is code inspection, not a claim of exhaustive XSS penetration testing. |
| Error handling | Already protected for unexpected errors; enhanced for login | Existing 500 handler returns a generic message, and logging records exception type/frames without the exception message. Login errors are generic 401 with `WWW-Authenticate: Bearer`. Malformed hashes safely fail login. Error responses include security headers. |
| Secrets | Requires review at baseline; no embedded credential identified in inspected application files | New JWT secret and demo passwords exist only in private ignored `.env`; `.env.example` contains placeholders. Startup rejects absent/short/placeholder signing secrets. No fallback signing secret or frontend secret was introduced. Source/evidence are checked for the actual local secret values before delivery. |
| Logging | Already protected for the fields actually emitted | Existing request tracing logs method, route template, status, duration and safe request ID, not body/Authorization/password/token values. Existing top-level redactor remains. Credential validation failures and unexpected errors have redaction regression tests. Future nested payload logging would require a separate redaction review; no such logging was added. |
| CORS | Requires review; no prior explicit policy | Same-origin Vite proxy already avoided cross-origin browser requirements. Added explicit origins for localhost/127.0.0.1:5173, required GET/POST/PATCH/OPTIONS methods, limited request headers and no credentialed wildcard. Allowed and denied preflights are tested. |
| Browser state | Confirmed missing authentication flow | In-memory session only, profile verification before dashboard mount, Bearer attached only to whitelisted relative backend routes, redirects rejected, requests marked no-store. Logout clears session and dashboard; stale responses cannot revive a previous session. |
| Browser security headers | Confirmed missing defense-in-depth | Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. Protected responses are no-store. Production CSP/TLS remain deployment work. |
| Probe behavior | Already read-only | Probe retrieves the device and runs a simulation; it neither changes status nor creates alerts. Regression test compares status/alerts before and after a viewer probe. |

## Verification

- Full backend: **48 passed**, including all original assertions, one Starlette/httpx deprecation warning.
- Authentication: valid/invalid/unknown-user login; safe profiles; missing, expired, wrong-signature, wrong-algorithm, future-issued and missing-claim tokens.
- Current-user enforcement: inactive/deleted users and admin demotion; inactive/malformed-hash login.
- Authorization: all protected read categories; viewer POST/PATCH denial; isolated admin registration/status update; read-only probe.
- Storage: username uniqueness, database role constraint, Argon2id verification, seed idempotency and no overwrite.
- Input/output: credential validation redaction, parameterized search, existing schema assertions, security headers, safe server errors, CORS allow/deny and request-log safety.
- Live API: both logins 200; missing/invalid tokens 401; viewer reads 200 and writes 403; safe profiles without hashes.
- Local storage: 17 devices, 4 alerts, 2 active users. Full original device/alert row comparison with backup succeeds.
- Frontend: TypeScript/Vite build and ESLint pass.
- Chromium browser: one end-to-end journey passes; login, password visibility, role controls, search/reset, logout, refresh, 401 handling, 403 session retention, empty storage/cookies, and desktop/mobile layout checked. No uncaught browser errors. Admin browser write controls are inspected without mutating preserved records; real writes are verified in isolated backend tests.
- Actual screenshots, console output and machine-readable reports are in `evidence/`. The report screenshot is rendered from actual captured test/build/API results, not a fabricated terminal image.

## Remaining Limits

Local HTTP only. No MFA, refresh-token rotation, server-side token revocation, password reset, account-management UI or production brute-force/rate-limiting control. Logout is browser-local; an already copied token remains valid until expiry unless its user is deactivated/deleted. Tokens identify users by username, so deletion/recreation of the same username before old tokens expire is not an implemented revocation strategy. SQLite stores UTC values but does not preserve timezone metadata on retrieval. Deployment needs HTTPS, managed secrets, production proxy/CORS/CSP configuration and dependency review.

These are explicit limits, not claims that production security is complete. No automated security scanner or external deployment is claimed. GitHub source publication does not deploy the application or its private local configuration.