from sqlalchemy.orm import Session

from app.models import MaintenanceRecord, Vehicle
from app.schemas.maintenance import MaintenanceIn


def add_record(db: Session, vehicle: Vehicle, data: MaintenanceIn) -> MaintenanceRecord:
    record = MaintenanceRecord(vehicle_id=vehicle.id, **data.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
