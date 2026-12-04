# NetPulse: Structured Logging and Request Tracing

This standalone project contains the Hands-on 3 NetPulse persistence baseline and the Hands-on 4 structured-logging and request-tracing capstone. The original Hands-on 3 source folder was not present in the workspace, so this folder reconstructs the documented API contract instead of modifying an existing project.

Screenshots and test evidence for the Hands-on exercises are collected in [Evidence](Evidence/README.md).

## Hands-on 9: Authentication And Secure Coding

The secured FastAPI + React capstone is in [Hands-on-9](Hands-on-9/README.md), with JWT login, Argon2id password hashing, admin/viewer permissions, 48 passing backend tests, and [seven evidence screenshots](Hands-on-9/evidence/README.md). See the [security assessment](Hands-on-9/SECURITY_ASSESSMENT.md) for verified controls and deployment limitations. Earlier capstone folders are unchanged.

## Run

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. SQLite data is stored in `netpulse.db` in the project working directory and persists across restarts. Tests use a temporary SQLite database and never use this persistent file.

Run the test suite with:

```bash
python -m pytest -q
```

## API

The API preserves the documented NetPulse routes: `GET /health`, device registration and listing, device lookup, status updates, `GET /devices/summary`, `GET /alerts`, and the simulated `GET /devices/{device_id}/probe`. Duplicate registration returns 409, unknown devices return 404, and invalid request data returns 422. An alert is written in the same transaction only when a device changes from online to offline; repeating the offline update does not create another alert. The probe is simulated and never changes device state.

## Structured logs and tracing

Application events are emitted as one JSON object per line. Useful fields include `event`, `level`, `timestamp`, `request_id`, and safe `device_id` values. INFO records describe successful operations, WARNING records describe handled 404/409 domain errors, and ERROR records describe unexpected failures without logging the exception message or request payload.

Each HTTP request receives a validated `X-Request-ID` (1-64 letters, numbers, underscores, or hyphens) or a generated UUID. The same value is returned in the response header and included in application events through structlog context variables. `request_id` correlates one HTTP request; `device_id` identifies the device affected by an operation.

The redaction processor masks exact top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`, case-insensitively. This is only a last-resort safety net. Do not log request bodies, personal data, credentials, or nested sensitive structures.

Uvicorn is the ASGI server and FastAPI is the ASGI application. The probe demonstrates asynchronous I/O waiting. The device routes use synchronous SQLAlchemy sessions through FastAPI's synchronous route handling; mixing synchronous database work with async routes can block an event loop, so keep database endpoints synchronous unless the database layer is made asynchronous. ASGI supports asynchronous applications and concurrency patterns that the older synchronous WSGI interface does not provide directly.

## Trace a status change

Register a device using `/docs`, then run:

```bash
curl -i -X PATCH "http://127.0.0.1:8000/devices/RTR-401/status" \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: lab-trace-401" \
  -d '{"status":"offline"}'
```

The response header should contain `X-Request-ID: lab-trace-401`. Search console JSON output for that ID and compare the `device_status_changed`, `offline_alert_created`, and `request_completed` events. Repeating the PATCH should not add another alert.
