"""User-related schemas (register, login, role updates)."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.auth import Token

# Uzbekistan phone format: +998 followed by 9 digits.
_PHONE_RE = re.compile(r"^\+998\d{9}$")


def _validate_phone(value: str) -> str:
    cleaned = value.strip().replace(" ", "")
    if not _PHONE_RE.match(cleaned):
        raise ValueError("phone must match +998XXXXXXXXX (12 chars total)")
    return cleaned


class UserCreate(BaseModel):
    """Payload for POST /api/auth/register."""

    phone: str = Field(..., min_length=12, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v: str) -> str:
        return _validate_phone(v)

    @field_validator("full_name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("full_name must not be empty")
        return v


class UserLogin(BaseModel):
    """Payload for POST /api/auth/login."""

    phone: str = Field(..., min_length=12, max_length=20)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v: str) -> str:
        return _validate_phone(v)


class UserOut(BaseModel):
    """User representation returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class RoleUpdate(BaseModel):
    """Payload for PUT /api/admin/users/{id}/role."""

    role: Literal["admin", "owner", "client"]


class LoginResponse(BaseModel):
    """Login response combines token and user info for client convenience."""

    token: Token
    user: UserOut
