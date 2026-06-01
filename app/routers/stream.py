"""Server-Sent Events stream for real-time slot updates."""
from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.database import get_db
from app.services import lot_service
from app.services.events import bus

router = APIRouter(prefix="/api/stream", tags=["stream"])

# Heartbeat interval in seconds — keeps the connection alive through proxies.
_HEARTBEAT_SECONDS = 15.0


@router.get("/parking-lots/{lot_id}")
async def stream_lot(lot_id: int, request: Request, db: Session = Depends(get_db)):
    # Validate the lot exists synchronously before opening the stream.
    lot = lot_service.get_lot(db, lot_id)
    if not lot.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="parking lot is inactive"
        )

    queue = await bus.subscribe(lot_id)

    async def event_generator() -> AsyncIterator[dict]:
        # Initial "hello" so clients can confirm the stream opened.
        yield {
            "event": "hello",
            "data": json.dumps({"lot_id": lot_id, "ok": True}),
        }
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=_HEARTBEAT_SECONDS)
                except asyncio.TimeoutError:
                    yield {"event": "heartbeat", "data": "{}"}
                    continue
                yield {
                    "event": payload.get("type", "message"),
                    "data": json.dumps(payload),
                }
        finally:
            await bus.unsubscribe(lot_id, queue)

    return EventSourceResponse(event_generator())
