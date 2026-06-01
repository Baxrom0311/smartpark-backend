"""Pydantic schemas for request/response payloads."""
from app.schemas.auth import Token, TokenPayload
from app.schemas.device import DeviceSensorPayload, DeviceSensorResult, SensorReading
from app.schemas.parking_lot import (
    LotCreate,
    LotOut,
    LotPublicOut,
    LotUpdate,
    OwnerAssign,
)
from app.schemas.parking_slot import (
    RateUpdate,
    SlotCreate,
    SlotOut,
    SlotStatusUpdate,
)
from app.schemas.reservation import (
    ReservationCreate,
    ReservationDetailOut,
    ReservationOut,
)
from app.schemas.user import (
    LoginResponse,
    RoleUpdate,
    UserCreate,
    UserLogin,
    UserOut,
)

__all__ = [
    "DeviceSensorPayload",
    "DeviceSensorResult",
    "LoginResponse",
    "LotCreate",
    "LotOut",
    "LotPublicOut",
    "LotUpdate",
    "OwnerAssign",
    "RateUpdate",
    "ReservationCreate",
    "ReservationDetailOut",
    "ReservationOut",
    "RoleUpdate",
    "SensorReading",
    "SlotCreate",
    "SlotOut",
    "SlotStatusUpdate",
    "Token",
    "TokenPayload",
    "UserCreate",
    "UserLogin",
    "UserOut",
]
