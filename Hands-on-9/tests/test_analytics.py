from datetime import datetime

from app.db.models import AlertRow, DeviceRow
from scripts.seed_alerts import DEMO_ALERTS, cleanup_alerts, seed_alerts


def test_empty_analytics(client):
    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-empty"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-empty"
    assert response.json() == {
        "total_devices": 0, "online_devices": 0, "offline_devices": 0,
        "by_type": [], "total_alerts": 0, "alerts_by_device": [],
        "repeated_alert_devices": [], "latest_alerts": [],
    }


def test_analytics_grouping_joins_and_latest_tie_break(client):
    with client.app.state.session_factory.begin() as session:
        session.add_all([
            DeviceRow(device_id="A", name="Router A", device_type="router", ip_address="192.0.2.1", status="online"),
            DeviceRow(device_id="B", name="Router B", device_type="router", ip_address="192.0.2.2", status="offline"),
            DeviceRow(device_id="C", name="Switch C", device_type="switch", ip_address="192.0.2.3", status="online"),
        ])
        session.add_all([
            AlertRow(id=1, device_id="A", message="older", timestamp=datetime(2026, 1, 1)),
            AlertRow(id=2, device_id="A", message="newer", timestamp=datetime(2026, 1, 2)),
            AlertRow(id=3, device_id="A", message="tie winner", timestamp=datetime(2026, 1, 2)),
            AlertRow(id=4, device_id="B", message="other", timestamp=datetime(2026, 1, 1)),
            AlertRow(id=5, device_id="missing", message="orphan", timestamp=datetime(2026, 1, 1)),
        ])
    result = client.get("/analytics/devices").json()
    assert (result["total_devices"], result["online_devices"], result["offline_devices"], result["total_alerts"]) == (3, 2, 1, 5)
    assert result["by_type"] == [
        {"device_type": "router", "total": 2, "online": 1, "offline": 1},
        {"device_type": "switch", "total": 1, "online": 1, "offline": 0},
    ]
    assert result["alerts_by_device"] == [
        {"device_id": "A", "name": "Router A", "alert_count": 3},
        {"device_id": "B", "name": "Router B", "alert_count": 1},
        {"device_id": "C", "name": "Switch C", "alert_count": 0},
    ]
    assert result["repeated_alert_devices"] == [{"device_id": "A", "name": "Router A", "alert_count": 3}]
    assert [(alert["id"], alert["message"]) for alert in result["latest_alerts"]] == [(3, "tie winner"), (4, "other")]


def test_demo_seed_is_repeatable_and_cleanup_preserves_other_alerts(client):
    factory = client.app.state.session_factory
    with factory.begin() as session:
        for index, name in enumerate(dict.fromkeys(name for name, _ in DEMO_ALERTS)):
            session.add(DeviceRow(device_id=f"device-{index}", name=name, device_type="router", ip_address=f"192.0.2.{index}", status="online"))
        session.add(AlertRow(device_id="device-0", message="Existing alert"))
    with factory.begin() as session:
        inserted, skipped = seed_alerts(session)
        assert len(inserted) == 4
        assert skipped == 0
    with factory.begin() as session:
        assert seed_alerts(session) == ([], 4)
    result = client.get("/analytics/devices").json()
    assert result["total_alerts"] == 5
    assert result["repeated_alert_devices"][0]["alert_count"] == 3
    with factory.begin() as session:
        assert cleanup_alerts(session) == 4
    result = client.get("/analytics/devices").json()
    assert result["total_alerts"] == 1
    assert result["latest_alerts"][0]["message"] == "Existing alert"
    assert result["total_devices"] == 3