"""Reservation router — client booking flow."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.reservation import (
    ReservationCreate,
    ReservationDetailOut,
    ReservationOut,
)
from app.services import reservation_service

router = APIRouter(prefix="/api/reservations", tags=["reservations"])


@router.post("", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReservationOut:
    res = reservation_service.create_reservation(
        db, user_id=user.id, slot_id=payload.slot_id
    )
    return ReservationOut.model_validate(res)


@router.put("/{reservation_id}/end", response_model=ReservationDetailOut)
def end_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReservationDetailOut:
    reservation_service.end_reservation(
        db, reservation_id=reservation_id, user_id=user.id
    )
    return reservation_service.get_detail(db, reservation_id, user_id=user.id)


@router.get("/my", response_model=List[ReservationOut])
def my_reservations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> List[ReservationOut]:
    return [
        ReservationOut.model_validate(r)
        for r in reservation_service.list_for_user(db, user.id)
    ]


@router.get("/{reservation_id}", response_model=ReservationDetailOut)
def get_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReservationDetailOut:
    return reservation_service.get_detail(db, reservation_id, user_id=user.id)
