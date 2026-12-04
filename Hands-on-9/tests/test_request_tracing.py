import json
import re

from app.routes.devices import get_device_service
from app.logging_config import redact_sensitive_fields


def test_generated_request_id_is_returned(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert re.fullmatch(r"[a-f0-9]{32}", response.headers["X-Request-ID"])


def test_original_error_and_probe_contracts(client):
    device = {
        "device_id": "RTR-CONTRACT-1",
        "name": "Contract Router",
        "device_type": "router",
        "ip_address": "192.168.10.51",
        "status": "online",
    }
    assert client.post("/devices", json=device).status_code == 201
    assert client.post("/devices", json=device).status_code == 409
    assert client.patch(
        "/devices/RTR-CONTRACT-1/status", json={"status": "unknown"}
    ).status_code == 422

    probe = client.get("/devices/RTR-CONTRACT-1/probe")
    assert probe.status_code == 200
    assert probe.json() == {
        "device_id": "RTR-CONTRACT-1",
        "reachable": True,
        "simulated": True,
    }
    assert client.get("/devices/RTR-CONTRACT-1").json()["status"] == "online"
    assert client.get("/alerts").json() == []


def test_unsafe_request_id_is_replaced(client):
    response = client.get("/health", headers={"X-Request-ID": "bad id\nvalue"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad id\nvalue"
    assert re.fullmatch(r"[a-f0-9]{32}", response.headers["X-Request-ID"])


def test_status_and_alert_events_share_request_id(client, capfd):
    created = client.post(
        "/devices",
        json={
            "device_id": "RTR-TRACE-1",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.168.10.41",
            "status": "online",
        },
    )
    assert created.status_code == 201

    response = client.patch(
        "/devices/RTR-TRACE-1/status",
        headers={"X-Request-ID": "lab-trace-401"},
        json={"status": "offline"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    assert len(client.get("/alerts").json()) == 1

    repeated = client.patch(
        "/devices/RTR-TRACE-1/status",
        headers={"X-Request-ID": "lab-trace-401"},
        json={"status": "offline"},
    )
    assert repeated.status_code == 200
    assert len(client.get("/alerts").json()) == 1

    records = [json.loads(line) for line in capfd.readouterr().out.splitlines() if line.startswith("{")]
    correlated = [record for record in records if record.get("request_id") == "lab-trace-401"]
    events = [record["event"] for record in correlated]
    assert "device_status_changed" in events
    assert "offline_alert_created" in events
    assert "request_completed" in events
    assert all(record.get("timestamp") and record.get("level") for record in correlated)


def test_unknown_device_is_logged_as_warning(client, capfd):
    response = client.get("/devices/UNKNOWN-404", headers={"X-Request-ID": "lab-trace-404"})

    assert response.status_code == 404
    records = [json.loads(line) for line in capfd.readouterr().out.splitlines() if line.startswith("{")]
    missing = [record for record in records if record.get("event") == "device_not_found"]
    assert len(missing) == 1
    assert missing[0]["level"] == "warning"
    assert missing[0]["device_id"] == "UNKNOWN-404"
    assert any(record.get("event") == "request_completed" and record.get("status_code") == 404 for record in records)


def test_unexpected_error_is_safe_and_keeps_request_id(client, capfd):
    def fail_service():
        raise RuntimeError("credential=DO-NOT-LOG")

    client.app.dependency_overrides[get_device_service] = fail_service
    response = client.get("/devices/summary", headers={"X-Request-ID": "lab-trace-500"})

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "lab-trace-500"
    assert response.json() == {"detail": "Internal server error"}
    output = capfd.readouterr().out
    assert "credential=DO-NOT-LOG" not in output
    records = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    errors = [record for record in records if record.get("event") == "request_failed"]
    assert len(errors) == 1
    assert errors[0]["exception_type"] == "RuntimeError"
    assert errors[0]["request_id"] == "lab-trace-500"
    assert any(record.get("event") == "request_completed" and record.get("status_code") == 500 for record in records)


def test_sensitive_top_level_fields_are_redacted():
    event = {"event": "sample", "Token": "DEMO-DO-NOT-USE", "device_id": "RTR-TEST"}

    result = redact_sensitive_fields(None, "info", event)

    assert result["Token"] == "***"
    assert result["device_id"] == "RTR-TEST"
    assert "DEMO-DO-NOT-USE" not in json.dumps(result)
