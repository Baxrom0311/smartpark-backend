"""JWT encoding and decoding helpers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from jose import JWTError, jwt

from app.config import get_settings
from app.schemas.auth import TokenPayload


class TokenError(Exception):
    """Raised when a token is invalid, expired, or malformed."""


def create_access_token(*, subject: str, role: str, expires_minutes: int | None = None) -> tuple[str, int]:
    """Create a signed JWT.

    Returns (token, expires_in_seconds).
    """
    settings = get_settings()
    minutes = expires_minutes if expires_minutes is not None else settings.jwt_exp_minutes
    expire = datetime.now(tz=timezone.utc) + timedelta(minutes=minutes)
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "exp": int(expire.timestamp()),
        "iat": int(datetime.now(tz=timezone.utc).timestamp()),
    }
    token = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_alg)
    return token, minutes * 60


def decode_token(token: str) -> TokenPayload:
    """Decode and validate a JWT, returning its payload.

    Raises TokenError on any failure.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg])
    except JWTError as exc:
        raise TokenError(f"invalid token: {exc}") from exc

    sub = payload.get("sub")
    role = payload.get("role")
    if not sub or not role:
        raise TokenError("token missing required claims")
    return TokenPayload(sub=sub, role=role, exp=payload.get("exp"))
