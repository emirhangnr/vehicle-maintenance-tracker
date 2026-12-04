from sqlalchemy.orm import Session

from app.models import MaintenanceRecord, Vehicle
from app.schemas.maintenance import MaintenanceIn

COMMON_MAINTENANCE_TYPES = [
    "Periyodik bakım",
    "Yağ değişimi",
    "Fren",
    "Lastik",
    "Akü",
    "Triger kayışı",
    "Muayene",
]


def add_record(db: Session, vehicle: Vehicle, data: MaintenanceIn) -> MaintenanceRecord:
    record = MaintenanceRecord(vehicle_id=vehicle.id, **data.model_dump())
    db.add(record)
    # A service done at a higher odometer reading means the vehicle has moved on (FR-2.5).
    if data.odometer_km is not None and data.odometer_km > vehicle.current_km:
        vehicle.current_km = data.odometer_km
    db.commit()
    db.refresh(record)
    return record
