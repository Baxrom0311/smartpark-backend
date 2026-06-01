"""Device sensor endpoint tests."""
from __future__ import annotations

from tests.conftest import auth_headers, login


def _admin_token(client) -> str:
    return login(client, "+998900000000", "admin12345")["token"]["access_token"]


def _seed_lot(client, slot_count=2) -> dict:
    h = auth_headers(_admin_token(client))
    lot = client.post(
        "/api/admin/parking-lots",
        json={"name": "DevLot", "hourly_rate": 5000},
        headers=h,
    ).json()
    for i in range(1, slot_count + 1):
        client.post(
            f"/api/admin/parking-lots/{lot['id']}/slots",
            json={"slot_number": i},
            headers=h,
        )
    return lot


def test_device_requires_key(client):
    lot = _seed_lot(client)
    resp = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": "esp32_001",
            "lot_id": lot["id"],
            "sensors": [{"slot_number": 1, "distance_cm": 5.0, "is_occupied": True}],
        },
    )
    assert resp.status_code == 401


def test_device_updates_slot_status(client):
    lot = _seed_lot(client, slot_count=2)
    headers = {"X-Device-Key": "test-device-key"}

    resp = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": "esp32_001",
            "lot_id": lot["id"],
            "sensors": [
                {"slot_number": 1, "distance_cm": 5.2, "is_occupied": True},
                {"slot_number": 2, "distance_cm": 150.0, "is_occupied": False},
            ],
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["accepted"] == 2
    assert body["updated"] == 1  # only slot 1 changed (slot 2 was already free)
    assert body["unknown_slots"] == []

    slots = client.get(f"/api/parking-lots/{lot['id']}/slots").json()
    by_num = {s["slot_number"]: s for s in slots}
    assert by_num[1]["status"] == "occupied"
    assert by_num[2]["status"] == "free"


def test_device_unknown_slot(client):
    lot = _seed_lot(client, slot_count=1)
    headers = {"X-Device-Key": "test-device-key"}

    resp = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": "esp32_002",
            "lot_id": lot["id"],
            "sensors": [
                {"slot_number": 99, "distance_cm": 5.0, "is_occupied": True},
            ],
        },
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["unknown_slots"] == [99]
    assert body["updated"] == 0


def test_device_does_not_overwrite_reserved(client):
    """If a slot is reserved, sensor 'free' must not unreserve it."""
    lot = _seed_lot(client, slot_count=1)
    admin_h = auth_headers(_admin_token(client))

    # Promote a client and reserve the slot
    from tests.conftest import register_user

    register_user(client, "+998910101010")
    user_token = login(client, "+998910101010")["token"]["access_token"]
    user_h = auth_headers(user_token)

    slot = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]
    r = client.post(
        "/api/reservations", json={"slot_id": slot["id"]}, headers=user_h
    )
    assert r.status_code == 201

    # Sensor reports free → must remain reserved
    headers = {"X-Device-Key": "test-device-key"}
    client.post(
        "/api/device/sensor-data",
        json={
            "device_id": "esp32_003",
            "lot_id": lot["id"],
            "sensors": [
                {"slot_number": slot["slot_number"], "distance_cm": 200.0, "is_occupied": False},
            ],
        },
        headers=headers,
    )

    refreshed = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]
    assert refreshed["status"] == "reserved"


def test_device_resolves_lot_via_sensor_id_prefix(client):
    """Per PROJECT_BRIEF, ESP32 only sends device_id+sensors. The backend
    must resolve the lot via parking_slots.sensor_id prefix once initial
    sightings have linked the slots to the device.
    """
    lot = _seed_lot(client, slot_count=2)
    headers = {"X-Device-Key": "test-device-key"}
    device_id = "esp32_seed"

    # First call carries lot_id so the backend can bind sensor_id on each slot.
    first = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": device_id,
            "lot_id": lot["id"],
            "sensors": [
                {"slot_number": 1, "distance_cm": 5.2, "is_occupied": True},
                {"slot_number": 2, "distance_cm": 5.0, "is_occupied": True},
            ],
        },
        headers=headers,
    )
    assert first.status_code == 200, first.text

    # Subsequent call omits lot_id — must still update the right slots.
    second = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": device_id,
            "sensors": [
                {"slot_number": 1, "distance_cm": 200.0, "is_occupied": False},
                {"slot_number": 2, "distance_cm": 5.0, "is_occupied": True},
            ],
        },
        headers=headers,
    )
    assert second.status_code == 200, second.text
    body = second.json()
    assert body["accepted"] == 2
    assert body["updated"] == 1  # slot 1 flipped occupied → free
    assert body["unknown_slots"] == []

    slots = client.get(f"/api/parking-lots/{lot['id']}/slots").json()
    by_num = {s["slot_number"]: s for s in slots}
    assert by_num[1]["status"] == "free"
    assert by_num[2]["status"] == "occupied"


def test_device_unknown_device_id_returns_404(client):
    """If the device is not registered to any slot (no lot_id, no matching
    sensor_id prefix), the request must be rejected with 404.
    """
    _seed_lot(client, slot_count=1)
    headers = {"X-Device-Key": "test-device-key"}

    resp = client.post(
        "/api/device/sensor-data",
        json={
            "device_id": "ghost_device",
            "sensors": [
                {"slot_number": 1, "distance_cm": 5.0, "is_occupied": True},
            ],
        },
        headers=headers,
    )
    assert resp.status_code == 404
