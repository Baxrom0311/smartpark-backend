"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-01 00:00:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="client"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("phone", name="uq_users_phone"),
    )
    op.create_index("ix_users_phone", "users", ["phone"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "parking_lots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column(
            "owner_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("hourly_rate", sa.Integer(), nullable=False, server_default="5000"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_parking_lots_owner_id", "parking_lots", ["owner_id"])
    op.create_index("ix_parking_lots_is_active", "parking_lots", ["is_active"])

    op.create_table(
        "parking_slots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "lot_id",
            sa.Integer(),
            sa.ForeignKey("parking_lots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slot_number", sa.Integer(), nullable=False),
        sa.Column("sensor_id", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="free"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("lot_id", "slot_number", name="uq_parking_slots_lot_number"),
    )
    op.create_index("ix_parking_slots_lot_id", "parking_slots", ["lot_id"])
    op.create_index("ix_parking_slots_sensor_id", "parking_slots", ["sensor_id"])

    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "slot_id",
            sa.Integer(),
            sa.ForeignKey("parking_slots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=True),
        sa.Column("total_cost", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_reservations_slot_id", "reservations", ["slot_id"])
    op.create_index("ix_reservations_user_id", "reservations", ["user_id"])
    op.create_index("ix_reservations_status", "reservations", ["status"])

    op.create_table(
        "sensor_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "slot_id",
            sa.Integer(),
            sa.ForeignKey("parking_slots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("distance_cm", sa.Float(), nullable=False),
        sa.Column("is_occupied", sa.Boolean(), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_sensor_logs_slot_id", "sensor_logs", ["slot_id"])
    op.create_index("ix_sensor_logs_recorded_at", "sensor_logs", ["recorded_at"])


def downgrade() -> None:
    op.drop_index("ix_sensor_logs_recorded_at", table_name="sensor_logs")
    op.drop_index("ix_sensor_logs_slot_id", table_name="sensor_logs")
    op.drop_table("sensor_logs")

    op.drop_index("ix_reservations_status", table_name="reservations")
    op.drop_index("ix_reservations_user_id", table_name="reservations")
    op.drop_index("ix_reservations_slot_id", table_name="reservations")
    op.drop_table("reservations")

    op.drop_index("ix_parking_slots_sensor_id", table_name="parking_slots")
    op.drop_index("ix_parking_slots_lot_id", table_name="parking_slots")
    op.drop_table("parking_slots")

    op.drop_index("ix_parking_lots_is_active", table_name="parking_lots")
    op.drop_index("ix_parking_lots_owner_id", table_name="parking_lots")
    op.drop_table("parking_lots")

    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_phone", table_name="users")
    op.drop_table("users")
