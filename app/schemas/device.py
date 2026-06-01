"""Device (ESP32) sensor payload schemas."""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    """Single sensor reading inside a device payload."""

    model_config = ConfigDict(from_attributes=True)

    slot_number: int = Field(..., ge=1, le=10_000)
    distance_cm: float = Field(..., ge=0.0, le=10_000.0)
    is_occupied: bool


class DeviceSensorPayload(BaseModel):
    """Body for POST /api/device/sensor-data sent by ESP32 firmware."""

    device_id: str = Field(..., min_length=1, max_length=50)
    lot_id: int = Field(..., ge=1, description="Parking lot id this device serves")
    sensors: List[SensorReading] = Field(..., min_length=1, max_length=64)


class DeviceSensorResult(BaseModel):
    """Response confirming how many slots were updated."""

    accepted: int
    updated: int
    unknown_slots: List[int] = Field(default_factory=list)
