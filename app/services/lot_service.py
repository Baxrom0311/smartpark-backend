"""Parking-lot business logic."""
from __future__ import annotations

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.enums import SlotStatus, UserRole
from app.models.parking_lot import ParkingLot
from app.models.parking_slot import ParkingSlot
from app.models.user import User
from app.schemas.parking_lot import LotCreate, LotPublicOut, LotUpdate


def _get_lot_or_404(db: Session, lot_id: int) -> ParkingLot:
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="parking lot not found")
    return lot


def get_lot(db: Session, lot_id: int) -> ParkingLot:
    return _get_lot_or_404(db, lot_id)


def list_lots(db: Session) -> List[ParkingLot]:
    return list(db.execute(select(ParkingLot).order_by(ParkingLot.id)).scalars())


def list_lots_by_owner(db: Session, owner_id: int) -> List[ParkingLot]:
    stmt = select(ParkingLot).where(ParkingLot.owner_id == owner_id).order_by(ParkingLot.id)
    return list(db.execute(stmt).scalars())


def create_lot(db: Session, payload: LotCreate) -> ParkingLot:
    if payload.owner_id is not None:
        owner = db.get(User, payload.owner_id)
        if owner is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="owner user not found"
            )
        if owner.role != UserRole.OWNER.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user must have role 'owner' to be assigned",
            )
    lot = ParkingLot(
        name=payload.name,
        address=payload.address,
        hourly_rate=payload.hourly_rate,
        owner_id=payload.owner_id,
        is_active=True,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


def update_lot(db: Session, lot_id: int, payload: LotUpdate) -> ParkingLot:
    lot = _get_lot_or_404(db, lot_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(lot, key, value)
    db.commit()
    db.refresh(lot)
    return lot


def delete_lot(db: Session, lot_id: int) -> None:
    lot = _get_lot_or_404(db, lot_id)
    db.delete(lot)
    db.commit()


def assign_owner(db: Session, lot_id: int, owner_id: int) -> ParkingLot:
    lot = _get_lot_or_404(db, lot_id)
    owner = db.get(User, owner_id)
    if owner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="owner user not found")
    if owner.role != UserRole.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user must have role 'owner' to be assigned",
        )
    lot.owner_id = owner_id
    db.commit()
    db.refresh(lot)
    return lot


def update_hourly_rate(db: Session, lot_id: int, hourly_rate: int) -> ParkingLot:
    lot = _get_lot_or_404(db, lot_id)
    lot.hourly_rate = hourly_rate
    db.commit()
    db.refresh(lot)
    return lot


def list_lots_with_counts(db: Session) -> List[LotPublicOut]:
    """Return all active lots with computed slot counts."""
    stmt = (
        select(
            ParkingLot.id,
            ParkingLot.name,
            ParkingLot.address,
            ParkingLot.hourly_rate,
            func.count(ParkingSlot.id).label("total_slots"),
            func.coalesce(
                func.sum(
                    case(
                        (ParkingSlot.status == SlotStatus.FREE.value, 1),
                        else_=0,
                    )
                ),
                0,
            ).label("free_slots"),
            func.coalesce(
                func.sum(
                    case(
                        (ParkingSlot.status == SlotStatus.OCCUPIED.value, 1),
                        else_=0,
                    )
                ),
                0,
            ).label("occupied_slots"),
            func.coalesce(
                func.sum(
                    case(
                        (ParkingSlot.status == SlotStatus.RESERVED.value, 1),
                        else_=0,
                    )
                ),
                0,
            ).label("reserved_slots"),
        )
        .select_from(ParkingLot)
        .outerjoin(
            ParkingSlot,
            (ParkingSlot.lot_id == ParkingLot.id) & (ParkingSlot.is_active.is_(True)),
        )
        .where(ParkingLot.is_active.is_(True))
        .group_by(ParkingLot.id)
        .order_by(ParkingLot.id)
    )
    rows = db.execute(stmt).all()
    return [
        LotPublicOut(
            id=row.id,
            name=row.name,
            address=row.address,
            hourly_rate=row.hourly_rate,
            total_slots=int(row.total_slots or 0),
            free_slots=int(row.free_slots or 0),
            occupied_slots=int(row.occupied_slots or 0),
            reserved_slots=int(row.reserved_slots or 0),
        )
        for row in rows
    ]


def get_lot_with_counts(db: Session, lot_id: int) -> Optional[LotPublicOut]:
    """Single lot with computed slot counts, queried directly by ID."""
    stmt = (
        select(
            ParkingLot.id,
            ParkingLot.name,
            ParkingLot.address,
            ParkingLot.hourly_rate,
            func.count(ParkingSlot.id).label("total_slots"),
            func.coalesce(
                func.sum(case((ParkingSlot.status == SlotStatus.FREE.value, 1), else_=0)), 0
            ).label("free_slots"),
            func.coalesce(
                func.sum(case((ParkingSlot.status == SlotStatus.OCCUPIED.value, 1), else_=0)), 0
            ).label("occupied_slots"),
            func.coalesce(
                func.sum(case((ParkingSlot.status == SlotStatus.RESERVED.value, 1), else_=0)), 0
            ).label("reserved_slots"),
        )
        .select_from(ParkingLot)
        .outerjoin(
            ParkingSlot,
            (ParkingSlot.lot_id == ParkingLot.id) & (ParkingSlot.is_active.is_(True)),
        )
        .where(ParkingLot.id == lot_id)
        .group_by(ParkingLot.id)
    )
    row = db.execute(stmt).one_or_none()
    if row is None:
        return None
    return LotPublicOut(
        id=row.id,
        name=row.name,
        address=row.address,
        hourly_rate=row.hourly_rate,
        total_slots=int(row.total_slots or 0),
        free_slots=int(row.free_slots or 0),
        occupied_slots=int(row.occupied_slots or 0),
        reserved_slots=int(row.reserved_slots or 0),
    )
