"""Public client router — list lots, view slots."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.parking_lot import LotPublicOut
from app.schemas.parking_slot import SlotOut
from app.services import lot_service, slot_service

router = APIRouter(prefix="/api/parking-lots", tags=["parking"])


@router.get("", response_model=List[LotPublicOut])
def list_public_lots(db: Session = Depends(get_db)) -> List[LotPublicOut]:
    return lot_service.list_lots_with_counts(db)


@router.get("/{lot_id}", response_model=LotPublicOut)
def get_public_lot(lot_id: int, db: Session = Depends(get_db)) -> LotPublicOut:
    entry = lot_service.get_lot_with_counts(db, lot_id)
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="parking lot not found")
    return entry


@router.get("/{lot_id}/slots", response_model=List[SlotOut])
def list_lot_slots(lot_id: int, db: Session = Depends(get_db)) -> List[SlotOut]:
    lot = lot_service.get_lot(db, lot_id)
    if not lot.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="parking lot is inactive"
        )
    return [SlotOut.model_validate(s) for s in slot_service.list_slots_for_lot(db, lot_id)]
