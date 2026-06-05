"""Parking slot schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


SlotStatusLiteral = Literal["free", "occupied", "reserved"]


class SlotCreate(BaseModel):
    """Payload for POST /api/admin/parking-lots/{id}/slots."""

    slot_number: int = Field(..., ge=1, le=10_000)
    sensor_id: Optional[str] = Field(default=None, max_length=50)


class SlotStatusUpdate(BaseModel):
    """Payload for manually adjusting slot status (admin tooling)."""

    status: SlotStatusLiteral


class RateUpdate(BaseModel):
    """Payload for PUT /api/owner/slots/{id}/rate.

    Per PROJECT_BRIEF, hourly_rate lives on the parent lot, not on the slot.
    Updating a slot's rate updates its lot's rate.
    """

    hourly_rate: int = Field(..., ge=0, le=10_000_000)


class SlotOut(BaseModel):
    """Slot representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    lot_id: int
    slot_number: int
    sensor_id: Optional[str]
    status: str
    is_active: bool
    updated_at: datetime
    last_distance_cm: Optional[float] = None
