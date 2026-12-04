# NetPulse: Hands-on 9

Authentication and secure coding capstone: FastAPI, SQLAlchemy, SQLite, React and TypeScript.

This independent Desktop copy extends `NetPulse-Capstone-Hands-on-7/Hands-on-7`. The Hands-on 7 source/database and the separate Hands-on 8 Django project were not modified. The supplied Hands-on 9 learner PDF guided the implementation. All four implementation stages were completed; intermediate prompt stops were treated as review checkpoints for this end-to-end task.

## Verified Results

| Check | Actual result |
| --- | --- |
| Original backend baseline | 14 tests passed |
| Original frontend baseline | Build succeeded |
| Final backend | 48 tests passed; one existing Starlette/httpx deprecation warning |
| Final frontend | TypeScript/Vite production build and ESLint passed |
| Browser | One automated end-to-end journey passed, with desktop and mobile checks |
| Database | 17 devices, 4 alerts, 2 active demo users |
| Preservation | Every original device and alert row matches the pre-security backup |
| First seed | Created 2, skipped 0 |
| Second seed | Created 0, skipped 2; no password or role overwritten |
| Live API | Both logins 200; missing/invalid token 401; viewer writes 403 |
| Admin writes | Registration 201 and status update 200 verified in isolated test databases |

The PDF's test counts are reference checkpoints, not results from this source. Existing assertions were retained, with the original client fixture now authenticated as a temporary test admin.

## Local Access

- Dashboard: http://127.0.0.1:5173
- Public health: http://127.0.0.1:8001/health
- Public Swagger: http://127.0.0.1:8001/docs
- Local usernames: `admin` and `viewer`.

Passwords are random, unique, and stored only in the ignored local `.env`, created with owner-only permissions. Open that file locally in your editor to obtain the password for each account. Never paste passwords into chat, screenshots or documentation. No password is embedded in the source or evidence.

## Backend Setup

From the project directory (Python 3.11+):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.setup_local
python -m scripts.seed_users
python -m scripts.seed_users
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

`scripts.setup_local` prompts for new passwords directly in the terminal without echoing them. For an unattended local demonstration, `python -m scripts.setup_local --generate-demo-passwords` creates random passwords without printing them; this option was used for the delivered local demo. Existing configuration is not overwritten. A strong random JWT secret is created locally, never a hardcoded fallback. Missing/placeholder signing configuration stops application startup.

The seeder requires distinct passwords of at least 12 characters. It creates missing accounts and skips existing usernames, without reactivating accounts or changing roles/passwords. Editing `.env` after seeding does not reset an existing user's password.

Before using an existing SQLite database, stop its writer and back it up. This project already contains the copied database and an ignored `backups/netpulse-before-security.db` snapshot. `Base.metadata.create_all()` adds the users table without replacing devices or alerts. Databases and backups are intentionally excluded from source publication. A new source-only checkout must supply its own copied database or seed inventory using the existing `python scripts/seed_devices.py` and `python scripts/seed_alerts.py` tools. Their dataset counts may differ from this delivery.

## Frontend Setup

Use a second terminal (Node 22+):

```bash
cd frontend
npm ci
npm run build
npm run lint
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Vite proxies `/auth`, `/devices`, `/alerts` and `/analytics` to `http://127.0.0.1:8001`. CORS permits only `http://localhost:5173` and `http://127.0.0.1:5173` by default. If ports are occupied, choose unused ports and update the local `CORS_ORIGINS` and `VITE_API_PROXY_TARGET` accordingly. The verification tools accept `NETPULSE_API_URL` and `NETPULSE_UI_URL` for custom ports.

## Authentication And Permissions

Argon2id hashes passwords using a one-way, salted password hashing scheme. JWT signing provides token integrity/authenticity using the server secret; it is not password hashing or encryption. JWT claims are readable. Tokens expire after 30 minutes and contain `sub`, `iat` and `exp`; the decoder requires those claims, a valid signature and the fixed HS256 algorithm. Unknown users receive dummy password-hash verification. Malformed stored hashes fail safely.

The backend looks up the active user and current role on every protected request. A deleted/deactivated user loses access immediately; demoting an admin takes effect without issuing a new token. Password hashes never appear in response schemas.

| Route | No valid token | Viewer | Admin |
| --- | --- | --- | --- |
| GET `/health`, `/docs`, `/openapi.json`, `/redoc` | Public | Public | Public |
| POST `/auth/login` | Public; invalid credentials 401 | Public | Public |
| GET `/auth/me` | 401 | Own safe profile | Own safe profile |
| GET `/devices`, `/devices/summary`, `/devices/{id}` | 401 | Allowed | Allowed |
| GET `/devices/{id}/probe` | 401 | Allowed, read-only simulation | Allowed, read-only simulation |
| GET `/alerts`, `/analytics/devices` | 401 | Allowed | Allowed |
| POST `/devices` | 401 | 403 | 201 on valid input |
| PATCH `/devices/{id}/status` | 401 | 403 | 200 on valid input |

The frontend loads protected data only after login and a successful profile request. Token and profile exist only in memory, never local/session storage or cookies. Logout clears session state and unmounts the dashboard; requests are aborted or stale responses ignored. Refresh requires login again. A 401 returns to login; a 403 reports lack of permission without logging out. Admins receive registration and status controls; viewers receive read-only data. UI visibility is not the security boundary.

## Validation And Evidence

With both local services running:

```bash
source .venv/bin/activate
python -m pytest -q
python -m scripts.verify_live
cd frontend
npm run lint
npm run build
npx playwright install chromium
npm run test:evidence
```

The browser evidence test reads local credentials directly without printing them. It disables traces, video, and automatic failure screenshots to avoid accidentally capturing secrets. The final screenshots contain cleared login fields or authenticated dashboards, never entered passwords or tokens. See [the evidence index](evidence/README.md), [security assessment](SECURITY_ASSESSMENT.md), and [actual verification report](evidence/verification-report.html).

`scripts.verify_live` compares all device/alert rows with the local pre-security snapshot. It deliberately performs no admin writes against the preserved demo database. Admin-write tests run only against temporary databases. To regenerate all evidence, save successful pytest/build output to the corresponding existing files in `evidence/` before running the browser test. The browser test uses the device count from `evidence/verification.json` rather than a fixed reference count.

## Deployment Limits

This is a local HTTP learning project, not a production deployment. It does not implement MFA, refresh tokens, token revocation, password reset, account management or production login rate limiting. Logout removes the browser's token but does not revoke a copied token. Use HTTPS, managed deployment secrets, monitored rate limiting, appropriate CSP, authentication lifecycle controls, and a production frontend/reverse-proxy configuration before deployment. Review external font loading and dependency advisories for the deployment environment. Ruff, Bandit and SonarQube were not installed.

GitHub submission uses the separate `Hands-on-9/` directory in [whatRohan/netpulse-capstone-project-](https://github.com/whatRohan/netpulse-capstone-project-). Earlier capstones are preserved. The local database, backups, credentials, dependencies and build output are excluded from publication.