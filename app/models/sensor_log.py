"""SensorLog model — historical record of every sensor reading."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.parking_slot import ParkingSlot


class SensorLog(Base):
    __tablename__ = "sensor_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(
        ForeignKey("parking_slots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    distance_cm: Mapped[float] = mapped_column(Float, nullable=False)
    is_occupied: Mapped[bool] = mapped_column(Boolean, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=func.now()
    )

    slot: Mapped["ParkingSlot"] = relationship("ParkingSlot", back_populates="sensor_logs")

    __table_args__ = (Index("ix_sensor_logs_recorded_at", "recorded_at"),)
