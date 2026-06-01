"""Device (ESP32) sensor payload schemas."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    """Single sensor reading inside a device payload."""

    model_config = ConfigDict(from_attributes=True)

    slot_number: int = Field(..., ge=1, le=10_000)
    distance_cm: float = Field(..., ge=0.0, le=10_000.0)
    is_occupied: bool


class DeviceSensorPayload(BaseModel):
    """Body for POST /api/device/sensor-data sent by ESP32 firmware.

    Per PROJECT_BRIEF, the canonical body is {device_id, sensors[]}. The optional
    `lot_id` is accepted for backwards-compatibility / explicit override but is
    not required: if omitted, the backend resolves the lot by matching slots
    whose sensor_id has the prefix `{device_id}:`.
    """

    device_id: str = Field(..., min_length=1, max_length=50)
    lot_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional override; if omitted, derived from slot sensor_id prefix.",
    )
    sensors: List[SensorReading] = Field(..., min_length=1, max_length=64)


class DeviceSensorResult(BaseModel):
    """Response confirming how many slots were updated."""

    accepted: int
    updated: int
    unknown_slots: List[int] = Field(default_factory=list)
