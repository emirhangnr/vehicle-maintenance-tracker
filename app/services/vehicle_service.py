from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Vehicle
from app.schemas.vehicle import VehicleIn


class DuplicatePlateError(Exception):
    """Raised when another vehicle already uses the given plate."""


def list_vehicles(db: Session) -> list[Vehicle]:
    return list(db.scalars(select(Vehicle).order_by(Vehicle.plate)))


def get_vehicle(db: Session, vehicle_id: int) -> Vehicle | None:
    return db.get(Vehicle, vehicle_id)


def _ensure_plate_is_free(db: Session, plate: str, exclude_id: int | None = None) -> None:
    query = select(Vehicle.id).where(Vehicle.plate == plate)
    if exclude_id is not None:
        query = query.where(Vehicle.id != exclude_id)
    if db.scalar(query) is not None:
        raise DuplicatePlateError(plate)


def create_vehicle(db: Session, data: VehicleIn) -> Vehicle:
    _ensure_plate_is_free(db, data.plate)
    vehicle = Vehicle(**data.model_dump())
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def highest_recorded_km(vehicle: Vehicle) -> int | None:
    """The highest odometer reading in the vehicle's maintenance records, if any."""
    readings = [r.odometer_km for r in vehicle.maintenance_records if r.odometer_km is not None]
    return max(readings, default=None)


def update_vehicle(db: Session, vehicle: Vehicle, data: VehicleIn) -> Vehicle:
    _ensure_plate_is_free(db, data.plate, exclude_id=vehicle.id)
    for field, value in data.model_dump().items():
        setattr(vehicle, field, value)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def delete_vehicle(db: Session, vehicle: Vehicle) -> None:
    db.delete(vehicle)
    db.commit()
