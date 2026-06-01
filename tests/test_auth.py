"""Auth endpoint tests."""
from __future__ import annotations

import pytest

from tests.conftest import auth_headers, login, register_user


def test_register_success(client):
    user = register_user(client, "+998901234567", name="Ali Test")
    assert user["phone"] == "+998901234567"
    assert user["role"] == "client"
    assert "password" not in user


def test_register_duplicate_phone(client):
    register_user(client, "+998901234567")
    resp = client.post(
        "/api/auth/register",
        json={"phone": "+998901234567", "password": "secret123", "full_name": "Dup"},
    )
    assert resp.status_code == 409


def test_register_invalid_phone(client):
    resp = client.post(
        "/api/auth/register",
        json={"phone": "12345", "password": "secret123", "full_name": "Bad"},
    )
    assert resp.status_code == 422


def test_login_success(client):
    register_user(client, "+998901234568")
    body = login(client, "+998901234568")
    assert "access_token" in body["token"]
    assert body["token"]["token_type"] == "bearer"
    assert body["user"]["phone"] == "+998901234568"


def test_login_wrong_password(client):
    register_user(client, "+998901234569")
    resp = client.post(
        "/api/auth/login",
        json={"phone": "+998901234569", "password": "wrong"},
    )
    assert resp.status_code == 401


def test_login_unknown_user(client):
    resp = client.post(
        "/api/auth/login",
        json={"phone": "+998901111111", "password": "secret123"},
    )
    assert resp.status_code == 401


def test_protected_endpoint_requires_token(client):
    resp = client.get("/api/reservations/my")
    assert resp.status_code == 401


def test_protected_endpoint_with_token(client):
    register_user(client, "+998901234570")
    token = login(client, "+998901234570")["token"]["access_token"]
    resp = client.get("/api/reservations/my", headers=auth_headers(token))
    assert resp.status_code == 200
    assert resp.json() == []


def test_jwt_roundtrip():
    from app.auth.jwt import create_access_token, decode_token

    token, expires_in = create_access_token(subject="42", role="admin")
    assert expires_in > 0
    payload = decode_token(token)
    assert payload.sub == "42"
    assert payload.role == "admin"


def test_jwt_invalid_token():
    from app.auth.jwt import TokenError, decode_token

    with pytest.raises(TokenError):
        decode_token("not.a.valid.jwt")


def test_password_hash_roundtrip():
    from app.auth.security import hash_password, verify_password

    h = hash_password("hunter2!")
    assert h != "hunter2!"
    assert verify_password("hunter2!", h)
    assert not verify_password("wrong", h)
