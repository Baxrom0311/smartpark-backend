"""Device (ESP32) sensor processing logic."""
from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import SlotStatus
from app.models.parking_slot import ParkingSlot
from app.models.sensor_log import SensorLog
from app.schemas.device import DeviceSensorPayload, DeviceSensorResult
from app.services.events import bus


def _resolve_slot_map(
    db: Session, payload: DeviceSensorPayload
) -> Dict[int, ParkingSlot]:
    """Return {slot_number: ParkingSlot} for the requested readings.

    Resolution strategy:
      1. If `lot_id` is provided, look up by (lot_id, slot_number).
      2. Otherwise, match slots whose `sensor_id` starts with `{device_id}:`
         (the convention written by this service on first sighting).
    """
    requested_numbers = [s.slot_number for s in payload.sensors]
    if payload.lot_id is not None:
        stmt = select(ParkingSlot).where(
            ParkingSlot.lot_id == payload.lot_id,
            ParkingSlot.slot_number.in_(requested_numbers),
        )
        return {s.slot_number: s for s in db.execute(stmt).scalars()}

    prefix = f"{payload.device_id}:"
    stmt = select(ParkingSlot).where(
        ParkingSlot.sensor_id.like(f"{prefix}%"),
        ParkingSlot.slot_number.in_(requested_numbers),
    )
    return {s.slot_number: s for s in db.execute(stmt).scalars()}


def _resolve_lot_id(
    payload: DeviceSensorPayload, slot_map: Dict[int, ParkingSlot]
) -> Optional[int]:
    """Pick a single lot_id for SSE fan-out and return it.

    Either explicit on the payload or unique across the matched slots.
    """
    if payload.lot_id is not None:
        return payload.lot_id
    distinct = {slot.lot_id for slot in slot_map.values()}
    if len(distinct) == 1:
        return next(iter(distinct))
    return None


def process_sensor_payload(db: Session, payload: DeviceSensorPayload) -> DeviceSensorResult:
    """Persist sensor logs and update slot statuses for a device payload.

    Returns counters and lists which slot_numbers were unknown.
    Raises HTTP 404 when no slots match the device at all.
    """
    accepted = len(payload.sensors)
    updated = 0
    unknown: List[int] = []

    slot_map = _resolve_slot_map(db, payload)
    if not slot_map and payload.lot_id is None:
        # Truly unknown device: no explicit lot and nothing seeded under
        # the device_id sensor prefix yet.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="no slots registered for this device",
        )

    lot_id_for_publish = _resolve_lot_id(payload, slot_map)
    changes_for_publish: List[dict] = []

    for reading in payload.sensors:
        slot = slot_map.get(reading.slot_number)
        if slot is None:
            unknown.append(reading.slot_number)
            continue

        # Always log every reading.
        log = SensorLog(
            slot_id=slot.id,
            distance_cm=float(reading.distance_cm),
            is_occupied=bool(reading.is_occupied),
        )
        db.add(log)

        new_status = (
            SlotStatus.OCCUPIED.value if reading.is_occupied else SlotStatus.FREE.value
        )
        # Do not overwrite an active reservation just because the sensor reads "free".
        # Reserved → free is allowed only when the user ends the reservation explicitly.
        # Reserved → occupied is allowed (someone parked in their reservation).
        if slot.status == SlotStatus.RESERVED.value and new_status == SlotStatus.FREE.value:
            continue

        # Bind sensor_id on first sighting for traceability and for the
        # device_id → lot_id fallback resolution.
        device_sensor_id = f"{payload.device_id}:{reading.slot_number}"
        if not slot.sensor_id:
            slot.sensor_id = device_sensor_id[:50]

        if slot.status != new_status:
            slot.status = new_status
            updated += 1
            changes_for_publish.append(
                {
                    "type": "slot_update",
                    "lot_id": slot.lot_id,
                    "slot_id": slot.id,
                    "slot_number": slot.slot_number,
                    "status": new_status,
                    "distance_cm": float(reading.distance_cm),
                }
            )

    db.commit()

    # Fan out via SSE bus (best-effort; ignored if no event loop).
    for evt in changes_for_publish:
        target_lot = evt["lot_id"]
        bus.publish_threadsafe(target_lot, evt)
        # Also fan out to a single-lot subscriber if the payload pinned one.
        if lot_id_for_publish is not None and lot_id_for_publish != target_lot:
            bus.publish_threadsafe(lot_id_for_publish, evt)

    return DeviceSensorResult(accepted=accepted, updated=updated, unknown_slots=unknown)
