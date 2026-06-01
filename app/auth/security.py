"""Password hashing helpers using bcrypt via passlib."""
from __future__ import annotations

from passlib.context import CryptContext

# bcrypt has a 72-byte input limit; passlib raises on longer passwords.
# We rely on schema validators to enforce reasonable max length (128 chars).
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Return a bcrypt hash of the given plaintext password."""
    if not isinstance(password, str) or not password:
        raise ValueError("password must be a non-empty string")
    # Bcrypt only uses the first 72 bytes; truncate explicitly to avoid passlib warnings.
    truncated = password.encode("utf-8")[:72].decode("utf-8", errors="ignore")
    return _pwd_context.hash(truncated)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password or not password_hash:
        return False
    truncated = password.encode("utf-8")[:72].decode("utf-8", errors="ignore")
    try:
        return _pwd_context.verify(truncated, password_hash)
    except ValueError:
        return False
