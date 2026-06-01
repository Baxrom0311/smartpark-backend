"""Owner endpoint tests."""
from __future__ import annotations

from datetime import datetime, timedelta

from tests.conftest import auth_headers, login, register_user


def _admin_token(client) -> str:
    return login(client, "+998900000000", "admin12345")["token"]["access_token"]


def _seed_owner_with_lot(client, slot_count=2):
    admin_h = auth_headers(_admin_token(client))
    register_user(client, "+998911111111", name="Owner")
    # Promote to owner
    owner_user = login(client, "+998911111111")["user"]
    client.put(
        f"/api/admin/users/{owner_user['id']}/role",
        json={"role": "owner"},
        headers=admin_h,
    )
    owner_token = login(client, "+998911111111")["token"]["access_token"]

    # Create lot owned by them
    lot = client.post(
        "/api/admin/parking-lots",
        json={"name": "OwnerLot", "hourly_rate": 8000, "owner_id": owner_user["id"]},
        headers=admin_h,
    ).json()
    for i in range(1, slot_count + 1):
        client.post(
            f"/api/admin/parking-lots/{lot['id']}/slots",
            json={"slot_number": i},
            headers=admin_h,
        )
    return owner_token, lot


def test_owner_my_lots(client):
    owner_token, lot = _seed_owner_with_lot(client)
    h = auth_headers(owner_token)
    resp = client.get("/api/owner/my-lots", headers=h)
    assert resp.status_code == 200
    assert any(l["id"] == lot["id"] for l in resp.json())


def test_owner_stats_and_history(client):
    owner_token, lot = _seed_owner_with_lot(client, slot_count=2)
    owner_h = auth_headers(owner_token)

    # Client makes a reservation, ends it for revenue
    register_user(client, "+998912121212")
    user_token = login(client, "+998912121212")["token"]["access_token"]
    user_h = auth_headers(user_token)

    slot = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]
    r = client.post(
        "/api/reservations", json={"slot_id": slot["id"]}, headers=user_h
    ).json()

    # Backdate so cost > 0
    from app import database as db_module
    from app.models.reservation import Reservation

    with db_module.SessionLocal() as session:
        row = session.get(Reservation, r["id"])
        row.start_time = datetime.utcnow() - timedelta(minutes=30)
        session.commit()

    end = client.put(f"/api/reservations/{r['id']}/end", headers=user_h)
    assert end.status_code == 200
    cost = end.json()["total_cost"]
    assert cost == 8000  # 30 min → 1 hour * 8000

    stats = client.get(f"/api/owner/my-lots/{lot['id']}/stats", headers=owner_h).json()
    assert stats["total_revenue"] == 8000
    assert stats["completed_reservations"] == 1
    assert stats["total_slots"] == 2

    history = client.get(f"/api/owner/my-lots/{lot['id']}/history", headers=owner_h).json()
    assert len(history) == 1
    assert history[0]["status"] == "completed"


def test_owner_cannot_see_others_lot(client):
    owner_token, lot = _seed_owner_with_lot(client)
    # Create a second owner
    admin_h = auth_headers(_admin_token(client))
    register_user(client, "+998913131313")
    other = login(client, "+998913131313")["user"]
    client.put(
        f"/api/admin/users/{other['id']}/role",
        json={"role": "owner"},
        headers=admin_h,
    )
    other_token = login(client, "+998913131313")["token"]["access_token"]

    resp = client.get(
        f"/api/owner/my-lots/{lot['id']}/stats", headers=auth_headers(other_token)
    )
    assert resp.status_code == 403


def test_owner_update_rate_via_slot(client):
    owner_token, lot = _seed_owner_with_lot(client)
    h = auth_headers(owner_token)
    slot = client.get(f"/api/parking-lots/{lot['id']}/slots").json()[0]

    resp = client.put(
        f"/api/owner/slots/{slot['id']}/rate",
        json={"hourly_rate": 12345},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.json()["hourly_rate"] == 12345
