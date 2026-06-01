"""Parking lot schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LotCreate(BaseModel):
    """Payload for POST /api/admin/parking-lots."""

    name: str = Field(..., min_length=1, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    hourly_rate: int = Field(default=5000, ge=0, le=10_000_000)
    owner_id: Optional[int] = Field(default=None, ge=1)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v


class LotUpdate(BaseModel):
    """Payload for PUT /api/admin/parking-lots/{id}. All fields optional."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    hourly_rate: Optional[int] = Field(default=None, ge=0, le=10_000_000)
    is_active: Optional[bool] = None


class OwnerAssign(BaseModel):
    """Payload for POST /api/admin/parking-lots/{id}/assign-owner."""

    owner_id: int = Field(..., ge=1)


class LotOut(BaseModel):
    """Lot representation for admin/owner."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    address: Optional[str]
    owner_id: Optional[int]
    is_active: bool
    hourly_rate: int
    created_at: datetime


class LotPublicOut(BaseModel):
    """Lot representation for public clients with computed counts."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    address: Optional[str]
    hourly_rate: int
    total_slots: int
    free_slots: int
    occupied_slots: int
    reserved_slots: int
