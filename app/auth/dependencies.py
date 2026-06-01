"""FastAPI dependencies for auth (JWT user, role guard, device key)."""
from __future__ import annotations

from typing import Iterable

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt import TokenError, decode_token
from app.config import get_settings
from app.database import get_db
from app.models.user import User

# tokenUrl is just informational for OpenAPI; clients send Authorization: Bearer ...
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from a Bearer JWT.

    Raises 401 on missing/invalid/expired token or unknown user.
    """
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exc
    try:
        payload = decode_token(token)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    try:
        user_id = int(payload.sub)
    except (TypeError, ValueError):
        raise credentials_exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_exc
    return user


def require_role(*roles: str):
    """Dependency factory that ensures the current user has one of the given roles."""
    allowed: tuple[str, ...] = tuple(roles)

    def _checker(current: User = Depends(get_current_user)) -> User:
        if current.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"role '{current.role}' not permitted; requires one of {list(allowed)}",
            )
        return current

    return _checker


def _normalize_roles(roles: Iterable[str]) -> tuple[str, ...]:
    return tuple(r.lower() for r in roles)


def verify_device_key(x_device_key: str | None = Header(default=None, alias="X-Device-Key")) -> str:
    """Validate the static device API key sent by ESP32 firmware."""
    settings = get_settings()
    if not x_device_key or x_device_key != settings.device_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or missing X-Device-Key",
        )
    return x_device_key
