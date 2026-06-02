"""FastAPI application entrypoint."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import database as db_module
from app.config import get_settings
from app.routers import (
    admin as admin_router,
    auth as auth_router,
    device as device_router,
    owner as owner_router,
    parking as parking_router,
    reservations as reservations_router,
    stream as stream_router,
)
from app.services import user_service

logger = logging.getLogger("smartpark")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def _bootstrap_admin() -> None:
    """Create the bootstrap admin user from settings if missing."""
    settings = get_settings()
    # Resolve SessionLocal at call time so test fixtures can monkeypatch it.
    db = db_module.SessionLocal()
    try:
        user_service.ensure_bootstrap_admin(db, settings.admin_phone, settings.admin_password)
        logger.info("bootstrap admin ensured for phone=%s", settings.admin_phone)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("bootstrap admin skipped: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _bootstrap_admin()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SmartPark API",
        version="0.1.0",
        description="SmartPark backend — parking-lot management with ESP32 sensors.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    static_dir = os.path.join(os.path.dirname(__file__), "static")
    if not os.path.exists(static_dir):
        os.makedirs(static_dir)
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/simulator", tags=["meta"])
    def get_simulator() -> FileResponse:
        return FileResponse(os.path.join(static_dir, "simulator.html"))

    app.include_router(auth_router.router)
    app.include_router(admin_router.router)
    app.include_router(owner_router.router)
    app.include_router(parking_router.router)
    app.include_router(reservations_router.router)
    app.include_router(device_router.router)
    app.include_router(stream_router.router)

    return app


app = create_app()
