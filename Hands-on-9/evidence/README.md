# Hands-on 9 Evidence

These are actual screenshots and outputs captured from the completed local application. No passwords, password hashes, JWTs or signing secrets are included.

| Evidence | Contents |
| --- | --- |
| [Login desktop](01-login-desktop.png) | Empty sign-in form and password visibility control |
| [Admin dashboard](02-admin-dashboard.png) | Admin identity, role, registration button, status controls, inventory and analytics |
| [Admin registration dialog](03-admin-device-form.png) | Actual admin-only device form; no persistent device was added |
| [Viewer dashboard](04-viewer-dashboard.png) | Viewer identity, read-only inventory and analytics, no write controls |
| [Viewer mobile](05-viewer-mobile.png) | Responsive 390px read-only dashboard; inventory table scrolls horizontally within its own area |
| [Mobile login](06-login-mobile.png) | Login required after refresh; credentials cleared |
| [Verification screenshot](07-verification-results.png) | Live 401/403 statuses, safe roles, seed runs, 48 passing backend tests, successful frontend build and browser checks |
| [Verification report](verification-report.html) | Readable HTML generated from actual saved outputs |
| [API/database results](verification.json) | Safe live statuses and full original-row preservation result |
| [Browser checks](browser-checks.json) | Timestamp and individually completed browser checks |
| [Browser runner output](browser-output.txt) | One passing end-to-end journey |
| [Backend output](pytest-output.txt) | 48 passing tests and the existing framework deprecation warning |
| [Original baseline](baseline-pytest.txt) | 14 tests passed before security changes |
| [Build output](build-output.txt) | Successful TypeScript/Vite production build |
| [Lint output](lint-output.txt) | Successful ESLint run |
| [First seed](seed-first.txt) / [second seed](seed-second.txt) | Two accounts inserted, then both skipped without changing existing users |

## Reproduce

Start the backend on port 8001 and frontend on 5173 from the project README. Keep `.env` private. From the project root:

```bash
source .venv/bin/activate
set -o pipefail
python -m pytest -q | tee evidence/pytest-output.txt
python -m scripts.verify_live
cd frontend
npm run lint | tee ../evidence/lint-output.txt
npm run build | tee ../evidence/build-output.txt
npx playwright install chromium
npm run test:evidence | tee ../evidence/browser-output.txt
```

The first/second seed files are the original observed runs. Re-seeding the delivered database skips both accounts; it does not recreate a first-run result. Tests separately prove first-run creation and repeat-run idempotency in temporary databases. Browser automation reads passwords locally without printing them, clears login inputs on submission, and captures only empty forms or authenticated views. Traces/video/automatic failure screenshots are disabled. The verification report contains selected safe statuses/profiles, never raw login responses.