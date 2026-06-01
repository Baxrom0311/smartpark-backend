"""Auth-related schemas (JWT tokens)."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class Token(BaseModel):
    """JWT access token returned by login."""

    model_config = ConfigDict(from_attributes=True)

    access_token: str = Field(..., description="Signed JWT access token")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Token lifetime in seconds")


class TokenPayload(BaseModel):
    """Decoded JWT claims."""

    sub: str = Field(..., description="Subject = user id as string")
    role: str = Field(..., description="User role (admin/owner/client)")
    exp: Optional[int] = Field(default=None, description="Unix expiration timestamp")
