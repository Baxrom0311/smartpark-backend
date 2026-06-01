"""Reservation business logic."""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import ReservationStatus, SlotStatus
from app.models.parking_lot import ParkingLot
from app.models.parking_slot import ParkingSlot
from app.models.reservation import Reservation
from app.schemas.reservation import ReservationDetailOut


def _utcnow() -> datetime:
    # Stored as naive UTC for cross-DB consistency (DateTime without tz in models).
    return datetime.now(tz=timezone.utc).replace(tzinfo=None)


def _get_or_404(db: Session, reservation_id: int) -> Reservation:
    res = db.get(Reservation, reservation_id)
    if res is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="reservation not found"
        )
    return res


def list_for_user(db: Session, user_id: int) -> List[Reservation]:
    stmt = (
        select(Reservation)
        .where(Reservation.user_id == user_id)
        .order_by(Reservation.id.desc())
    )
    return list(db.execute(stmt).scalars())


def list_for_lot(db: Session, lot_id: int, *, only_completed: bool = False) -> List[Reservation]:
    stmt = (
        select(Reservation)
        .join(ParkingSlot, ParkingSlot.id == Reservation.slot_id)
        .where(ParkingSlot.lot_id == lot_id)
        .order_by(Reservation.id.desc())
    )
    if only_completed:
        stmt = stmt.where(Reservation.status == ReservationStatus.COMPLETED.value)
    return list(db.execute(stmt).scalars())


def create_reservation(db: Session, *, user_id: int, slot_id: int) -> Reservation:
    slot = db.get(ParkingSlot, slot_id)
    if slot is None or not slot.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="slot not available"
        )
    if slot.status != SlotStatus.FREE.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"slot is not free (current status: {slot.status})",
        )

    # Defensive: ensure the user has no other active reservation.
    existing = db.execute(
        select(Reservation).where(
            Reservation.user_id == user_id,
            Reservation.status == ReservationStatus.ACTIVE.value,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="user already has an active reservation",
        )

    now = _utcnow()
    reservation = Reservation(
        slot_id=slot.id,
        user_id=user_id,
        start_time=now,
        end_time=None,
        total_cost=0,
        status=ReservationStatus.ACTIVE.value,
    )
    slot.status = SlotStatus.RESERVED.value
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    db.refresh(slot)
    return reservation


def end_reservation(db: Session, *, reservation_id: int, user_id: Optional[int] = None) -> Reservation:
    res = _get_or_404(db, reservation_id)
    if user_id is not None and res.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="not your reservation"
        )
    if res.status != ReservationStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"reservation is not active (status: {res.status})",
        )

    slot = db.get(ParkingSlot, res.slot_id)
    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="orphan reservation: slot missing",
        )
    lot = db.get(ParkingLot, slot.lot_id)
    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="orphan reservation: lot missing",
        )

    now = _utcnow()
    elapsed = (now - res.start_time).total_seconds()
    if elapsed < 0:
        elapsed = 0
    # Bill in whole-hour increments, rounded up. Minimum 1 hour if any time elapsed.
    hours = math.ceil(elapsed / 3600.0) if elapsed > 0 else 0
    if elapsed > 0 and hours == 0:
        hours = 1
    total_cost = hours * lot.hourly_rate

    res.end_time = now
    res.total_cost = total_cost
    res.status = ReservationStatus.COMPLETED.value
    slot.status = SlotStatus.FREE.value
    db.commit()
    db.refresh(res)
    return res


def get_detail(db: Session, reservation_id: int, *, user_id: Optional[int] = None) -> ReservationDetailOut:
    stmt = (
        select(Reservation)
        .where(Reservation.id == reservation_id)
        .options(joinedload(Reservation.slot).joinedload(ParkingSlot.lot))
    )
    res = db.execute(stmt).scalar_one_or_none()
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="reservation not found")
    if user_id is not None and res.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not your reservation")

    end = res.end_time or _utcnow()
    elapsed = max(int((end - res.start_time).total_seconds()), 0)
    return ReservationDetailOut(
        id=res.id,
        slot_id=res.slot_id,
        user_id=res.user_id,
        start_time=res.start_time,
        end_time=res.end_time,
        total_cost=res.total_cost,
        status=res.status,
        created_at=res.created_at,
        elapsed_seconds=elapsed,
        hourly_rate=res.slot.lot.hourly_rate,
        lot_id=res.slot.lot_id,
        lot_name=res.slot.lot.name,
        slot_number=res.slot.slot_number,
        slot=res.slot,  # type: ignore[arg-type]
    )
