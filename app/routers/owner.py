"""Owner router — own lots, stats, history, rate updates."""
from __future__ import annotations

from datetime import datetime, time, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, require_role
from app.database import get_db
from app.models.enums import ReservationStatus, UserRole
from app.models.parking_lot import ParkingLot
from app.models.parking_slot import ParkingSlot
from app.models.user import User
from app.schemas.parking_lot import LotOut
from app.schemas.parking_slot import RateUpdate
from app.schemas.reservation import ReservationOut
from app.services import lot_service, reservation_service, slot_service

router = APIRouter(
    prefix="/api/owner",
    tags=["owner"],
    dependencies=[Depends(require_role(UserRole.OWNER.value, UserRole.ADMIN.value))],
)


def _ensure_owns_lot(db: Session, lot_id: int, user: User) -> ParkingLot:
    lot = lot_service.get_lot(db, lot_id)
    if lot.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="not your parking lot"
        )
    return lot


def _ensure_owns_slot(db: Session, slot_id: int, user: User) -> ParkingSlot:
    slot = slot_service.get_slot(db, slot_id)
    lot = lot_service.get_lot(db, slot.lot_id)
    if lot.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="not your slot"
        )
    return slot


@router.get("/my-lots", response_model=List[LotOut])
def my_lots(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> List[LotOut]:
    return [LotOut.model_validate(l) for l in lot_service.list_lots_by_owner(db, user.id)]


@router.get("/my-lots/{lot_id}/stats", response_model=Dict[str, Any])
def lot_stats(
    lot_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    lot = _ensure_owns_lot(db, lot_id, user)
    counts = lot_service.get_lot_with_counts(db, lot_id)

    today_start = datetime.combine(datetime.now(tz=timezone.utc).date(), time.min)
    completed = reservation_service.list_for_lot(db, lot_id, only_completed=True)
    today_revenue = sum(
        r.total_cost for r in completed
        if r.end_time is not None and r.end_time >= today_start
    )
    total_revenue = sum(r.total_cost for r in completed)

    return {
        "lot_id": lot.id,
        "name": lot.name,
        "hourly_rate": lot.hourly_rate,
        "total_slots": counts.total_slots if counts else 0,
        "free_slots": counts.free_slots if counts else 0,
        "occupied_slots": counts.occupied_slots if counts else 0,
        "reserved_slots": counts.reserved_slots if counts else 0,
        "today_revenue": today_revenue,
        "total_revenue": total_revenue,
        "completed_reservations": len(completed),
    }


@router.get("/my-lots/{lot_id}/history", response_model=List[ReservationOut])
def lot_history(
    lot_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> List[ReservationOut]:
    _ensure_owns_lot(db, lot_id, user)
    return [
        ReservationOut.model_validate(r)
        for r in reservation_service.list_for_lot(db, lot_id)
    ]


@router.put("/slots/{slot_id}/rate", response_model=LotOut)
def update_slot_rate(
    slot_id: int,
    payload: RateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LotOut:
    """Update the hourly rate of the lot owning this slot.

    Per PROJECT_BRIEF, hourly_rate is a lot-level field. This endpoint is exposed
    on slots for API symmetry, but it updates the parent lot's rate.
    """
    slot = _ensure_owns_slot(db, slot_id, user)
    lot = lot_service.update_hourly_rate(db, slot.lot_id, payload.hourly_rate)
    return LotOut.model_validate(lot)


# Make ReservationStatus importable here so routers/__init__ doesn't blow up via mypy in some setups.
__all__ = ["router", "ReservationStatus"]
