"""Admin endpoints + role guard tests."""
from __future__ import annotations

from tests.conftest import auth_headers, login, register_user


def _admin_token(client) -> str:
    # Bootstrap admin is created by lifespan with phone +998900000000 / pass admin12345.
    body = login(client, "+998900000000", "admin12345")
    assert body["user"]["role"] == "admin"
    return body["token"]["access_token"]


def test_admin_lifecycle(client):
    admin = _admin_token(client)
    h = auth_headers(admin)

    # Create lot
    resp = client.post(
        "/api/admin/parking-lots",
        json={"name": "Central", "address": "Tashkent", "hourly_rate": 6000},
        headers=h,
    )
    assert resp.status_code == 201
    lot = resp.json()
    assert lot["name"] == "Central"
    lot_id = lot["id"]

    # List
    resp = client.get("/api/admin/parking-lots", headers=h)
    assert resp.status_code == 200
    assert any(l["id"] == lot_id for l in resp.json())

    # Update
    resp = client.put(
        f"/api/admin/parking-lots/{lot_id}",
        json={"hourly_rate": 7500},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.json()["hourly_rate"] == 7500

    # Add slot
    resp = client.post(
        f"/api/admin/parking-lots/{lot_id}/slots",
        json={"slot_number": 1},
        headers=h,
    )
    assert resp.status_code == 201
    slot = resp.json()
    assert slot["status"] == "free"

    # Duplicate slot number → 409
    resp = client.post(
        f"/api/admin/parking-lots/{lot_id}/slots",
        json={"slot_number": 1},
        headers=h,
    )
    assert resp.status_code == 409

    # Promote a user to owner and assign
    register_user(client, "+998901111111", name="Owner One")
    user2 = register_user(client, "+998902222222", name="Owner Two")
    resp = client.put(
        f"/api/admin/users/{user2['id']}/role",
        json={"role": "owner"},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "owner"

    # Assign owner to lot
    resp = client.post(
        f"/api/admin/parking-lots/{lot_id}/assign-owner",
        json={"owner_id": user2["id"]},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.json()["owner_id"] == user2["id"]

    # Assigning a non-owner-role user fails
    not_owner = register_user(client, "+998903333333")
    resp = client.post(
        f"/api/admin/parking-lots/{lot_id}/assign-owner",
        json={"owner_id": not_owner["id"]},
        headers=h,
    )
    assert resp.status_code == 400

    # Delete lot
    resp = client.delete(f"/api/admin/parking-lots/{lot_id}", headers=h)
    assert resp.status_code == 204


def test_admin_route_rejects_client(client):
    register_user(client, "+998904444444")
    token = login(client, "+998904444444")["token"]["access_token"]
    resp = client.get("/api/admin/parking-lots", headers=auth_headers(token))
    assert resp.status_code == 403


def test_admin_route_rejects_anon(client):
    resp = client.get("/api/admin/parking-lots")
    assert resp.status_code == 401
