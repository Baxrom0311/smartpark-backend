"""Pytest fixtures: isolated SQLite DB per test, FastAPI TestClient."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure the backend root is on sys.path so `import app...` works when running
# `pytest` from any directory.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Force test settings before any app import. These override any inherited env
# (e.g. a parent shell that has DEVICE_API_KEY exported) so the test suite is
# fully hermetic.
os.environ["DATABASE_URL"] = "sqlite:///./_test_smartpark.db"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["DEVICE_API_KEY"] = "test-device-key"
os.environ["ADMIN_PHONE"] = "+998900000000"
os.environ["ADMIN_PASSWORD"] = "admin12345"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

# Import after env is set so settings are read correctly.
from app import database as db_module  # noqa: E402
from app import models  # noqa: E402,F401  ensures all ORM classes register with Base
from app.database import Base  # noqa: E402


@pytest.fixture(scope="function")
def test_engine(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    url = f"sqlite:///{db_file}"
    engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)

    # Patch the application's engine + session factory so all code uses ours.
    monkeypatch.setattr(db_module, "engine", engine, raising=True)
    monkeypatch.setattr(db_module, "SessionLocal", TestingSession, raising=True)

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def client(test_engine):
    # Re-import main here so it picks up the patched SessionLocal/engine.
    from app.main import create_app
    app = create_app()

    with TestClient(app) as c:
        yield c


def register_user(client: TestClient, phone: str, password: str = "secret123", name: str = "Test User") -> dict:
    resp = client.post(
        "/api/auth/register",
        json={"phone": phone, "password": password, "full_name": name},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def login(client: TestClient, phone: str, password: str = "secret123") -> dict:
    resp = client.post("/api/auth/login", json={"phone": phone, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
