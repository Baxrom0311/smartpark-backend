"""Reservation schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.parking_slot import SlotOut


class ReservationCreate(BaseModel):
    """Payload for POST /api/reservations."""

    slot_id: int = Field(..., ge=1)


class ReservationOut(BaseModel):
    """Reservation summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slot_id: int
    user_id: int
    start_time: datetime
    end_time: Optional[datetime]
    total_cost: int
    status: str
    created_at: datetime


class ReservationDetailOut(BaseModel):
    """Reservation with embedded slot info and lot context."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slot_id: int
    user_id: int
    start_time: datetime
    end_time: Optional[datetime]
    total_cost: int
    status: str
    created_at: datetime
    elapsed_seconds: int
    hourly_rate: int
    lot_id: int
    lot_name: str
    slot_number: int
    slot: SlotOut
