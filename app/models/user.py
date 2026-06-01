"""User model."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.parking_lot import ParkingLot
    from app.models.reservation import Reservation


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=UserRole.CLIENT.value)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.now(),
    )

    # Relationships
    owned_lots: Mapped[List["ParkingLot"]] = relationship(
        "ParkingLot", back_populates="owner", foreign_keys="ParkingLot.owner_id"
    )
    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation", back_populates="user"
    )

    __table_args__ = (Index("ix_users_role", "role"),)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<User id={self.id} phone={self.phone} role={self.role}>"
