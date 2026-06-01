"""Device router — receives sensor data from ESP32 firmware."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import verify_device_key
from app.database import get_db
from app.schemas.device import DeviceSensorPayload, DeviceSensorResult
from app.services import device_service

router = APIRouter(prefix="/api/device", tags=["device"])


@router.post(
    "/sensor-data",
    response_model=DeviceSensorResult,
    dependencies=[Depends(verify_device_key)],
)
def submit_sensor_data(
    payload: DeviceSensorPayload, db: Session = Depends(get_db)
) -> DeviceSensorResult:
    return device_service.process_sensor_payload(db, payload)
