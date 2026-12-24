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
OTHER_TYPE = "Diğer"

NEWEST_FIRST = "desc"
OLDEST_FIRST = "asc"

R = TypeVar("R", bound=MaintenanceRecord)


def type_key(maintenance_type: str) -> str:
    """Normalize a maintenance type so "Yağ değişimi" and " YAĞ  DEĞİŞİMİ" compare equal."""
    # str.lower() maps "İ" to "i" + combining dot; apply Turkish casing first.
    text = " ".join(maintenance_type.split()).replace("İ", "i").replace("I", "ı")
    return text.lower()


def resolve_type(choice: str, other: str) -> str:
    """Maintenance type from the form: the chosen list item, or the free text when "Diğer" is chosen."""
    return other if choice.strip() == OTHER_TYPE else choice


def split_type(maintenance_type: str) -> tuple[str, str]:
    """Inverse of resolve_type, for showing a stored or submitted type in the form again."""
    if not maintenance_type.strip():
        return "", ""
    for known in COMMON_MAINTENANCE_TYPES:
        if type_key(known) == type_key(maintenance_type):
            return known, ""
    return OTHER_TYPE, maintenance_type


def add_record(db: Session, vehicle: Vehicle, data: MaintenanceIn) -> MaintenanceRecord:
    record = MaintenanceRecord(vehicle_id=vehicle.id, **data.model_dump())
    db.add(record)
    # A service done at a higher odometer reading means the vehicle has moved on (FR-2.5).
    if data.odometer_km is not None and data.odometer_km > vehicle.current_km:
        vehicle.current_km = data.odometer_km
    db.commit()
    db.refresh(record)
    return record


def get_record(db: Session, vehicle: Vehicle, record_id: int) -> MaintenanceRecord | None:
    record = db.get(MaintenanceRecord, record_id)
    return record if record is not None and record.vehicle_id == vehicle.id else None


def delete_record(db: Session, record: MaintenanceRecord) -> None:
    # The vehicle's odometer is left as is: kilometres only move forward. Reminders are derived
    # from the remaining records, so they update on their own.
    # Removing it from the vehicle's collection deletes it (delete-orphan) and keeps loaded objects in sync.
    record.vehicle.maintenance_records.remove(record)
    db.commit()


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
