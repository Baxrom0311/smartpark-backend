"""Device (ESP32) sensor processing logic."""
from __future__ import annotations

from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import SlotStatus
from app.models.parking_slot import ParkingSlot
from app.models.sensor_log import SensorLog
from app.schemas.device import DeviceSensorPayload, DeviceSensorResult
from app.services.events import bus


def process_sensor_payload(db: Session, payload: DeviceSensorPayload) -> DeviceSensorResult:
    """Persist sensor logs and update slot statuses for a device payload.

    Returns counters and lists which slot_numbers were unknown.
    """
    accepted = len(payload.sensors)
    updated = 0
    unknown: List[int] = []

    # Pre-fetch all matching slots for the lot in one query.
    requested_numbers = [s.slot_number for s in payload.sensors]
    stmt = select(ParkingSlot).where(
        ParkingSlot.lot_id == payload.lot_id,
        ParkingSlot.slot_number.in_(requested_numbers),
    )
    slot_map = {s.slot_number: s for s in db.execute(stmt).scalars()}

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

        new_status = SlotStatus.OCCUPIED.value if reading.is_occupied else SlotStatus.FREE.value
        # Do not overwrite an active reservation just because the sensor reads "free".
        # Reserved → free is allowed only when the user ends the reservation explicitly.
        # Reserved → occupied is allowed (someone parked in their reservation).
        if slot.status == SlotStatus.RESERVED.value and new_status == SlotStatus.FREE.value:
            continue

        # Optional: bind sensor_id on first sighting for traceability.
        device_sensor_id = f"{payload.device_id}:{reading.slot_number}"
        if not slot.sensor_id:
            slot.sensor_id = device_sensor_id[:50]

        if slot.status != new_status:
            slot.status = new_status
            updated += 1
            changes_for_publish.append(
                {
                    "type": "slot_update",
                    "lot_id": payload.lot_id,
                    "slot_id": slot.id,
                    "slot_number": slot.slot_number,
                    "status": new_status,
                    "distance_cm": float(reading.distance_cm),
                }
            )

    db.commit()

    # Fan out via SSE bus (best-effort; ignored if no event loop).
    for evt in changes_for_publish:
        bus.publish_threadsafe(payload.lot_id, evt)

    return DeviceSensorResult(accepted=accepted, updated=updated, unknown_slots=unknown)
