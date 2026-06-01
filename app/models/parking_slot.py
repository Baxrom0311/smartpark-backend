"""ParkingSlot model."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import SlotStatus

if TYPE_CHECKING:
    from app.models.parking_lot import ParkingLot
    from app.models.reservation import Reservation
    from app.models.sensor_log import SensorLog


class ParkingSlot(Base):
    __tablename__ = "parking_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    lot_id: Mapped[int] = mapped_column(
        ForeignKey("parking_lots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slot_number: Mapped[int] = mapped_column(Integer, nullable=False)
    sensor_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SlotStatus.FREE.value
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    lot: Mapped["ParkingLot"] = relationship("ParkingLot", back_populates="slots")
    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation", back_populates="slot"
    )
    sensor_logs: Mapped[List["SensorLog"]] = relationship(
        "SensorLog", back_populates="slot", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("lot_id", "slot_number", name="uq_parking_slots_lot_number"),
    )
