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
        ("plate", "00 ABC 12", "Plaka geçerli bir Türkiye plakası"),
        ("plate", "82 AB 123", "Plaka geçerli bir Türkiye plakası"),
        ("plate", "34 ABCD 12", "Plaka geçerli bir Türkiye plakası"),
        ("plate", "34 A 123", "Plaka geçerli bir Türkiye plakası"),
        ("plate", "34 AB 12345", "Plaka geçerli bir Türkiye plakası"),
        ("brand", "A<b>", "Marka yalnızca harf, rakam"),
        ("model", "x" * 31, "Model en fazla 30 karakter"),
        ("current_km", "2000001", "Kilometre en fazla 2.000.000"),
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


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("34abc123", "34 ABC 123"), ("06 a 1234", "06 A 1234"), ("81zz999", "81 ZZ 999"), ("01ab1234", "01 AB 1234")],
)
def test_plate_is_normalized_to_standard_format(raw, expected):
    assert VehicleIn(plate=raw, brand="Örnek-Marka", model="C 200 d").plate == expected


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


def test_odometer_cannot_be_wound_back_below_maintenance_records(db, vehicle):
    vehicle.maintenance_records.append(
        MaintenanceRecord(maintenance_type="Fren", service_date=date(2026, 1, 1), odometer_km=52000)
    )
    vehicle.maintenance_records.append(MaintenanceRecord(maintenance_type="Akü", service_date=date(2026, 2, 1)))
    db.commit()
    assert vehicle_service.highest_recorded_km(vehicle) == 52000

    values = {"plate": "34 ABC 123", "brand": "A", "model": "B"}
    with pytest.raises(ValidationError) as exc:
        VehicleIn.model_validate({**values, "current_km": "51999"}, context={"min_km": 52000})
    assert "en yüksek kilometreden (52.000 km) düşük olamaz" in error_messages(exc.value)["current_km"]
    assert VehicleIn.model_validate({**values, "current_km": "52000"}, context={"min_km": 52000}).current_km == 52000


def test_highest_recorded_km_is_none_without_readings(vehicle):
    assert vehicle_service.highest_recorded_km(vehicle) is None
