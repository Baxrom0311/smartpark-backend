"""Client/reservation flow tests."""
from __future__ import annotations

import time
from datetime import datetime, timedelta

from tests.conftest import auth_headers, login, register_user


def _admin_token(client) -> str:
    return login(client, "+998900000000", "admin12345")["token"]["access_token"]


def _seed_lot_with_slots(client, headers, name="Lot A", rate=10000, slot_count=3) -> dict:
    resp = client.post(
        "/api/admin/parking-lots",
        json={"name": name, "address": "addr", "hourly_rate": rate},
        headers=headers,
    )
    assert resp.status_code == 201
    lot = resp.json()
    for i in range(1, slot_count + 1):
        s = client.post(
            f"/api/admin/parking-lots/{lot['id']}/slots",
            json={"slot_number": i},
            headers=headers,
        )
        assert s.status_code == 201
    return lot


def test_public_lot_listing_and_slot_view(client):
    admin = _admin_token(client)
    lot = _seed_lot_with_slots(client, auth_headers(admin), slot_count=4)

    resp = client.get("/api/parking-lots")
    assert resp.status_code == 200
    public = resp.json()
    assert len(public) == 1
    assert public[0]["total_slots"] == 4
    assert public[0]["free_slots"] == 4

    resp = client.get(f"/api/parking-lots/{lot['id']}/slots")
    assert resp.status_code == 200
    assert len(resp.json()) == 4


def test_reservation_full_flow(client):
    admin = _admin_token(client)
    lot = _seed_lot_with_slots(client, auth_headers(admin), rate=10000, slot_count=2)

    register_user(client, "+998905555555", name="Bobur")
    user_token = login(client, "+998905555555")["token"]["access_token"]
    h = auth_headers(user_token)

    slots = client.get(f"/api/parking-lots/{lot['id']}/slots").json()
    free_slot = next(s for s in slots if s["status"] == "free")

    # Create reservation
    resp = client.post(
        "/api/reservations",
        json={"slot_id": free_slot["id"]},
        headers=h,
    )
    assert resp.status_code == 201
    reservation = resp.json()
    assert reservation["status"] == "active"
    assert reservation["total_cost"] == 0

    # Slot should now be reserved
    slots = client.get(f"/api/parking-lots/{lot['id']}/slots").json()
    assert next(s for s in slots if s["id"] == free_slot["id"])["status"] == "reserved"

    # End reservation
    # Backdate start_time so cost is computed predictably (simulate 2 hours).
    from app import database as db_module
    from app.models.reservation import Reservation

    with db_module.SessionLocal() as session:
        r = session.get(Reservation, reservation["id"])
        r.start_time = datetime.utcnow() - timedelta(hours=2, minutes=5)
        session.commit()

    resp = client.put(f"/api/reservations/{reservation['id']}/end", headers=h)
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["status"] == "completed"
    # ceil(125min/60) = 3 hours; 3 * 10000 = 30000
    assert detail["total_cost"] == 30000
    assert detail["hourly_rate"] == 10000

    # Slot is free again
    slots = client.get(f"/api/parking-lots/{lot['id']}/slots").json()
    assert next(s for s in slots if s["id"] == free_slot["id"])["status"] == "free"

    # Listed in my reservations
    resp = client.get("/api/reservations/my", headers=h)
    assert resp.status_code == 200
    assert any(r["id"] == reservation["id"] for r in resp.json())


def test_cannot_reserve_taken_slot(client):
    admin = _admin_token(client)
    lot = _seed_lot_with_slots(client, auth_headers(admin), slot_count=1)

    register_user(client, "+998906666666")
    register_user(client, "+998907777777")
    t1 = login(client, "+998906666666")["token"]["access_token"]
    t2 = login(client, "+998907777777")["token"]["access_token"]

    slot = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]

    r1 = client.post("/api/reservations", json={"slot_id": slot["id"]}, headers=auth_headers(t1))
    assert r1.status_code == 201

    r2 = client.post("/api/reservations", json={"slot_id": slot["id"]}, headers=auth_headers(t2))
    assert r2.status_code == 409


def test_cannot_end_others_reservation(client):
    admin = _admin_token(client)
    lot = _seed_lot_with_slots(client, auth_headers(admin), slot_count=1)

    register_user(client, "+998908888888")
    register_user(client, "+998909999999")
    t1 = login(client, "+998908888888")["token"]["access_token"]
    t2 = login(client, "+998909999999")["token"]["access_token"]

    slot = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]
    r = client.post(
        "/api/reservations", json={"slot_id": slot["id"]}, headers=auth_headers(t1)
    ).json()

    resp = client.put(f"/api/reservations/{r['id']}/end", headers=auth_headers(t2))
    assert resp.status_code == 403
