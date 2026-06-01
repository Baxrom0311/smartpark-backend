"""Auth router — register + login."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.jwt import create_access_token
from app.database import get_db
from app.schemas.auth import Token
from app.schemas.user import LoginResponse, UserCreate, UserLogin, UserOut
from app.services import user_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> UserOut:
    user = user_service.create_user(db, payload)
    return UserOut.model_validate(user)


@router.post("/login", response_model=LoginResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> LoginResponse:
    user = user_service.authenticate(db, payload.phone, payload.password)
    token, expires_in = create_access_token(subject=str(user.id), role=user.role)
    return LoginResponse(
        token=Token(access_token=token, token_type="bearer", expires_in=expires_in),
        user=UserOut.model_validate(user),
    )
