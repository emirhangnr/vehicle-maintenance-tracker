"""F1 vehicle rules: validation and CRUD service."""

from datetime import date

import pytest
from pydantic import ValidationError

from app.models import MaintenanceRecord
from app.schemas.common import error_messages
from app.schemas.vehicle import VehicleIn
from app.services import vehicle_service


def test_vehicle_input_is_normalized():
    data = VehicleIn(plate="  34   abc 123 ", brand=" Örnek ", model="A", year="", current_km="")
    assert data.plate == "34 ABC 123"
    assert data.brand == "Örnek"
    assert data.year is None
    assert data.current_km == 0


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("plate", "", "Plaka zorunludur."),
        ("year", "1900", "Model yılı 1950 ile"),
        ("year", str(date.today().year + 2), "Model yılı 1950 ile"),
        ("year", "abc", "Model yılı bir tam sayı olmalıdır."),
        ("current_km", "-1", "Kilometre negatif olamaz."),
    ],
)
def test_invalid_vehicle_input_gives_turkish_message(field, value, message):
    values = {"plate": "34 ABC 123", "brand": "A", "model": "B", field: value}
    with pytest.raises(ValidationError) as exc:
        VehicleIn(**values)
    assert error_messages(exc.value)[field].startswith(message)


def test_create_list_update_and_get(db):
    created = vehicle_service.create_vehicle(db, VehicleIn(plate="06 XYZ 456", brand="A", model="B"))
    vehicle_service.create_vehicle(db, VehicleIn(plate="01 AAA 01", brand="C", model="D"))

    assert [v.plate for v in vehicle_service.list_vehicles(db)] == ["01 AAA 01", "06 XYZ 456"]

    vehicle_service.update_vehicle(db, created, VehicleIn(plate="06 XYZ 456", brand="Yeni", model="B", current_km=1000))
    assert vehicle_service.get_vehicle(db, created.id).brand == "Yeni"
    assert vehicle_service.get_vehicle(db, created.id).current_km == 1000


def test_duplicate_plate_is_rejected_on_create_and_update(db, vehicle):
    with pytest.raises(vehicle_service.DuplicatePlateError):
        vehicle_service.create_vehicle(db, VehicleIn(plate="34 abc 123", brand="X", model="Y"))

    other = vehicle_service.create_vehicle(db, VehicleIn(plate="06 XYZ 456", brand="X", model="Y"))
    with pytest.raises(vehicle_service.DuplicatePlateError):
        vehicle_service.update_vehicle(db, other, VehicleIn(plate="34 ABC 123", brand="X", model="Y"))


def test_delete_vehicle_removes_its_maintenance_records(db, vehicle):
    vehicle.maintenance_records.append(MaintenanceRecord(maintenance_type="Fren", service_date=date(2026, 1, 1)))
    db.commit()

    vehicle_service.delete_vehicle(db, vehicle)

    assert vehicle_service.get_vehicle(db, vehicle.id) is None
    assert db.query(MaintenanceRecord).count() == 0
