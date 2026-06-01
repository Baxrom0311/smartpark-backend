"""Admin router — parking lots, slots, role management."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth.dependencies import require_role
from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.parking_lot import LotCreate, LotOut, LotUpdate, OwnerAssign
from app.schemas.parking_slot import SlotCreate, SlotOut
from app.schemas.user import RoleUpdate, UserOut
from app.services import lot_service, slot_service, user_service

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_role(UserRole.ADMIN.value))],
)


@router.post("/parking-lots", response_model=LotOut, status_code=status.HTTP_201_CREATED)
def create_lot(payload: LotCreate, db: Session = Depends(get_db)) -> LotOut:
    lot = lot_service.create_lot(db, payload)
    return LotOut.model_validate(lot)


@router.get("/parking-lots", response_model=List[LotOut])
def list_lots(db: Session = Depends(get_db)) -> List[LotOut]:
    return [LotOut.model_validate(l) for l in lot_service.list_lots(db)]


@router.get("/parking-lots/{lot_id}", response_model=LotOut)
def get_lot(lot_id: int, db: Session = Depends(get_db)) -> LotOut:
    return LotOut.model_validate(lot_service.get_lot(db, lot_id))


@router.put("/parking-lots/{lot_id}", response_model=LotOut)
def update_lot(lot_id: int, payload: LotUpdate, db: Session = Depends(get_db)) -> LotOut:
    return LotOut.model_validate(lot_service.update_lot(db, lot_id, payload))


@router.delete(
    "/parking-lots/{lot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_lot(lot_id: int, db: Session = Depends(get_db)) -> Response:
    lot_service.delete_lot(db, lot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/parking-lots/{lot_id}/slots",
    response_model=SlotOut,
    status_code=status.HTTP_201_CREATED,
)
def create_slot(lot_id: int, payload: SlotCreate, db: Session = Depends(get_db)) -> SlotOut:
    slot = slot_service.create_slot(db, lot_id, payload)
    return SlotOut.model_validate(slot)


@router.get("/parking-lots/{lot_id}/slots", response_model=List[SlotOut])
def list_slots(lot_id: int, db: Session = Depends(get_db)) -> List[SlotOut]:
    return [SlotOut.model_validate(s) for s in slot_service.list_slots_for_lot(db, lot_id)]


@router.post("/parking-lots/{lot_id}/assign-owner", response_model=LotOut)
def assign_owner(
    lot_id: int, payload: OwnerAssign, db: Session = Depends(get_db)
) -> LotOut:
    return LotOut.model_validate(lot_service.assign_owner(db, lot_id, payload.owner_id))


@router.put("/users/{user_id}/role", response_model=UserOut)
def change_user_role(
    user_id: int, payload: RoleUpdate, db: Session = Depends(get_db)
) -> UserOut:
    user: User = user_service.update_role(db, user_id, payload.role)
    return UserOut.model_validate(user)
