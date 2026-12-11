from collections.abc import Iterable
from typing import TypeVar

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

NEWEST_FIRST = "desc"
OLDEST_FIRST = "asc"

R = TypeVar("R", bound=MaintenanceRecord)


def type_key(maintenance_type: str) -> str:
    """Normalize a maintenance type so "Yağ değişimi" and " YAĞ  DEĞİŞİMİ" compare equal."""
    # str.lower() maps "İ" to "i" + combining dot; apply Turkish casing first.
    text = " ".join(maintenance_type.split()).replace("İ", "i").replace("I", "ı")
    return text.lower()


def add_record(db: Session, vehicle: Vehicle, data: MaintenanceIn) -> MaintenanceRecord:
    record = MaintenanceRecord(vehicle_id=vehicle.id, **data.model_dump())
    db.add(record)
    # A service done at a higher odometer reading means the vehicle has moved on (FR-2.5).
    if data.odometer_km is not None and data.odometer_km > vehicle.current_km:
        vehicle.current_km = data.odometer_km
    db.commit()
    db.refresh(record)
    return record


def history(records: Iterable[R], maintenance_type: str | None = None, order: str = NEWEST_FIRST) -> list[R]:
    """Maintenance history sorted by service date (FR-3.2), optionally limited to one type (FR-3.3)."""
    if maintenance_type:
        wanted = type_key(maintenance_type)
        records = [r for r in records if type_key(r.maintenance_type) == wanted]
    return sorted(records, key=lambda r: (r.service_date, r.id), reverse=order != OLDEST_FIRST)


def type_options(records: Iterable[MaintenanceRecord]) -> list[str]:
    """Distinct maintenance types for the filter, alphabetically; the first spelling seen wins."""
    seen: dict[str, str] = {}
    for record in records:
        seen.setdefault(type_key(record.maintenance_type), record.maintenance_type)
    return sorted(seen.values(), key=type_key)
