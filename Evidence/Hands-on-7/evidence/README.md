# Hands-on 7 Evidence

The dashboard and Swagger screenshots show the running application with the local demo data. The captured pytest and seed output is from the verification run; the database and backups are intentionally excluded from Git.

- `dashboard.png`: device distribution, repeated-alert device, and latest alerts.
- `swagger.png`: live `GET /analytics/devices` response.
- `pytest.png` and `pytest-output.txt`: the recorded backend test output (14 passed, one dependency warning). The screenshot shows the output in a browser.
- `seed-output.txt`: two seed runs demonstrating idempotency; both skipped the four alerts already present.
- `build-output.txt`: successful production build.

The demo alerts have IDs 1, 2, 3 and 4. The dashboard shows 17 devices, four alerts and one repeated-alert device, Cisco-Core-Router-01, with two alerts. The two fresh database backups are recorded in `seed-output.txt`; they remain local under `backups/` and are excluded from Git. SQLite's `PRAGMA integrity_check` returned `ok`.