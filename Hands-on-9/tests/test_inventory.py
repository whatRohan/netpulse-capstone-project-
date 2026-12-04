from sqlalchemy import select

from app.db.models import DeviceRow
from app.routes.devices import DEFAULT_PAGE_SIZE
from scripts.seed_devices import DEVICES, seed_devices


def test_list_filters_pagination_and_validation(client):
    for index in range(15):
        response = client.post("/devices", json={
            "device_id": f"device-{index:02}",
            "name": f"Cisco {index}" if index % 2 == 0 else f"Other {index}",
            "device_type": "router" if index % 2 == 0 else "switch",
            "ip_address": f"192.0.2.{index}",
            "status": "online" if index % 2 == 0 else "offline",
        })
        assert response.status_code == 201

    assert len(client.get("/devices").json()) == 15
    assert len(client.get("/devices", params={"offset": 2}).json()) == DEFAULT_PAGE_SIZE
    assert [device["device_id"] for device in client.get("/devices", params={"limit": 2, "offset": 5}).json()] == ["device-05", "device-06"]
    filtered = client.get("/devices", params={"status": "offline", "device_type": "switch", "search": "OTHER"}, headers={"X-Request-ID": "inventory-test"})
    assert len(filtered.json()) == 7
    assert filtered.headers["X-Request-ID"] == "inventory-test"
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert client.get("/devices", params=params).status_code == 422


def test_seed_is_idempotent_and_preserves_existing_devices(client):
    factory = client.app.state.session_factory
    with factory.begin() as session:
        session.add(DeviceRow(device_id="original", name="Original", device_type="router", ip_address="192.0.2.1", status="online"))
    with factory.begin() as session:
        assert seed_devices(session) == (15, 0)
    with factory.begin() as session:
        assert seed_devices(session) == (0, 15)
        devices = session.scalars(select(DeviceRow)).all()
        assert len(devices) == 16
        assert session.get(DeviceRow, "original").name == "Original"
        assert {(row.name, row.device_type, row.ip_address, row.status) for row in devices if row.device_id != "original"} == set(DEVICES)


def test_registration_validation_duplicates_and_persistence(client):
    device = {
        "device_id": "RTR-106",
        "name": "Chennai-Edge-Router",
        "device_type": "router",
        "ip_address": "192.168.80.10",
    }
    for field, value in (("name", "  "), ("device_type", "  "), ("ip_address", "invalid")):
        assert client.post("/devices", json={**device, field: value}).status_code == 422
    assert client.post("/devices", json={key: value for key, value in device.items() if key != "device_id"}).status_code == 422

    created = client.post("/devices", json=device, headers={"X-Request-ID": "register-106"})
    assert created.status_code == 201
    assert created.headers["X-Request-ID"] == "register-106"
    assert created.json() == {**device, "status": "online"}
    assert client.post("/devices", json=device).status_code == 409
    assert client.get("/devices/RTR-106").json() == created.json()
    with client.app.state.session_factory() as session:
        assert session.get(DeviceRow, "RTR-106").name == device["name"]


def test_combined_filters_and_empty_search(client):
    for index, status in enumerate(("online", "offline")):
        assert client.post("/devices", json={
            "device_id": f"router-{index}", "name": f"Chennai {index}",
            "device_type": "router", "ip_address": f"192.0.2.{index}", "status": status,
        }).status_code == 201
    response = client.get("/devices", params={"search": "chennai", "status": "online", "device_type": "router"})
    assert [device["device_id"] for device in response.json()] == ["router-0"]
    assert client.get("/devices", params={"search": "NoSuchDevice"}).json() == []