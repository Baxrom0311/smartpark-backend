"""Slot business logic."""
from __future__ import annotations

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import SlotStatus
from app.models.parking_lot import ParkingLot
from app.models.parking_slot import ParkingSlot
from app.schemas.parking_slot import SlotCreate


def _get_or_404(db: Session, slot_id: int) -> ParkingSlot:
    slot = db.get(ParkingSlot, slot_id)
    if slot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="slot not found")
    return slot


def get_slot(db: Session, slot_id: int) -> ParkingSlot:
    return _get_or_404(db, slot_id)


def list_slots_for_lot(db: Session, lot_id: int) -> List[ParkingSlot]:
    stmt = (
        select(ParkingSlot)
        .where(ParkingSlot.lot_id == lot_id)
        .order_by(ParkingSlot.slot_number)
    )
    return list(db.execute(stmt).scalars())


def get_slot_by_number(db: Session, lot_id: int, slot_number: int) -> Optional[ParkingSlot]:
    stmt = select(ParkingSlot).where(
        ParkingSlot.lot_id == lot_id, ParkingSlot.slot_number == slot_number
    )
    return db.execute(stmt).scalar_one_or_none()


def create_slot(db: Session, lot_id: int, payload: SlotCreate) -> ParkingSlot:
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="parking lot not found")
    slot = ParkingSlot(
        lot_id=lot_id,
        slot_number=payload.slot_number,
        sensor_id=payload.sensor_id,
        status=SlotStatus.FREE.value,
        is_active=True,
    )
    db.add(slot)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="slot_number already exists in this lot",
        ) from exc
    db.refresh(slot)
    return slot


def set_status(db: Session, slot: ParkingSlot, new_status: str, *, commit: bool = True) -> ParkingSlot:
    valid = {s.value for s in SlotStatus}
    if new_status not in valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"invalid status '{new_status}'",
        )
    slot.status = new_status
    if commit:
        db.commit()
        db.refresh(slot)
    return slot
