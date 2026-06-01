"""Authentication and authorization helpers."""
from app.auth.dependencies import (
    get_current_user,
    require_role,
    verify_device_key,
)
from app.auth.jwt import create_access_token, decode_token
from app.auth.security import hash_password, verify_password

__all__ = [
    "create_access_token",
    "decode_token",
    "get_current_user",
    "hash_password",
    "require_role",
    "verify_device_key",
    "verify_password",
]
