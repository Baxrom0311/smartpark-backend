"""User-related business logic."""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.security import hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import UserCreate


def get_by_phone(db: Session, phone: str) -> Optional[User]:
    return db.execute(select(User).where(User.phone == phone)).scalar_one_or_none()


def get_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def create_user(db: Session, payload: UserCreate, *, role: str = UserRole.CLIENT.value) -> User:
    if role not in {r.value for r in UserRole}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"invalid role '{role}'",
        )
    existing = get_by_phone(db, payload.phone)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="phone already registered",
        )
    user = User(
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, phone: str, password: str) -> User:
    user = get_by_phone(db, phone)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid phone or password",
        )
    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid phone or password",
        )
    return user


def update_role(db: Session, user_id: int, new_role: str) -> User:
    if new_role not in {r.value for r in UserRole}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"invalid role '{new_role}'",
        )
    user = get_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="user not found",
        )
    user.role = new_role
    db.commit()
    db.refresh(user)
    return user


def ensure_bootstrap_admin(db: Session, phone: str, password: str) -> User:
    """Idempotently create or upgrade the bootstrap admin user."""
    user = get_by_phone(db, phone)
    if user is None:
        user = User(
            phone=phone,
            password_hash=hash_password(password),
            full_name="System Admin",
            role=UserRole.ADMIN.value,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    if user.role != UserRole.ADMIN.value:
        user.role = UserRole.ADMIN.value
        db.commit()
        db.refresh(user)
    return user
