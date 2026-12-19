# SmartPark — Backend

FastAPI backend for SmartPark: ultrasonic sensors report slot occupancy, drivers
reserve a slot, and lot owners see live state — all over one API.

[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](app/main.py)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Alembic-4169E1?logo=postgresql&logoColor=white)](alembic/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## The system

| Repo | Part |
|---|---|
| **smartpark-backend** (here) | FastAPI API, database, SSE stream |
| [smartpark-esp32](https://github.com/Baxrom0311/smartpark-esp32) | 4 × HC-SR04 firmware reporting slot occupancy |
| [smartpark-android](https://github.com/Baxrom0311/smartpark-android) | Kotlin / Compose client |

## Routers

| Router | Purpose |
|---|---|
| `auth` | Registration and JWT login |
| `parking` | Public lot and slot listings |
| `reservations` | Create, view and cancel a booking |
| `owner` | Lot-owner views and per-lot statistics |
| `admin` | Administrative operations |
| `device` | Sensor ingest, authenticated with a device API key — not a user token |
| `stream` | **SSE** feed of slot changes, so clients update without polling |

Models: `user`, `parking_lot`, `parking_slot`, `reservation`, `sensor_log`.

## Why SSE and not WebSockets

Slot state is one-directional — the server publishes, clients only listen. SSE gives
that with plain HTTP, automatic browser reconnection and no extra protocol upgrade
to proxy, which matters when the API sits behind ordinary nginx.

## Run

```bash
cp .env.example .env            # DATABASE_URL, JWT_SECRET, DEVICE_API_KEY
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload   # docs at /docs
```

A bootstrap admin is created from the settings on first start if it does not exist.

> **Note** — an earlier revision committed a `.env` with development credentials.
> It has been removed; rotate anything you reused from it.

## License

MIT — see [LICENSE](LICENSE).
