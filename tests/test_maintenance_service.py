"""F2 and F3: maintenance record validation, odometer rule and history."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.common import error_messages
from app.schemas.maintenance import MaintenanceIn
from app.services import maintenance_service


def record_input(**overrides) -> MaintenanceIn:
    values = {"maintenance_type": "Yağ değişimi", "service_date": "2026-11-01", **overrides}
    return MaintenanceIn(**values)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1.500,50", "1500.50"), ("1.500", "1500.00"), ("1500.5", "1500.50"), ("0", "0.00")],
)
def test_cost_accepts_turkish_and_plain_formats(raw, expected):
    assert record_input(cost=raw).cost == Decimal(expected)


@pytest.mark.parametrize(
    ("overrides", "field", "message"),
    [
        ({"maintenance_type": ""}, "maintenance_type", "Bakım tipi zorunludur."),
        ({"service_date": ""}, "service_date", "Bakım tarihi zorunludur."),
        ({"cost": "-5"}, "cost", "Maliyet negatif olamaz."),
        ({"cost": "10,555"}, "cost", "Maliyet en fazla iki ondalık"),
        ({"odometer_km": "-1"}, "odometer_km", "Kilometre negatif olamaz."),
        ({"next_due_date": "2026-10-01"}, "next_due_date", "Sonraki bakım tarihi, bakım tarihinden önce olamaz."),
    ],
)
def test_invalid_record_input_gives_turkish_message(overrides, field, message):
    with pytest.raises(ValidationError) as exc:
        record_input(**overrides)
    assert error_messages(exc.value)[field].startswith(message)


def test_add_record_raises_vehicle_odometer_but_never_lowers_it(db, vehicle):
    maintenance_service.add_record(db, vehicle, record_input(odometer_km="52000"))
    assert vehicle.current_km == 52000

    maintenance_service.add_record(db, vehicle, record_input(odometer_km="100"))
    assert vehicle.current_km == 52000
    assert len(vehicle.maintenance_records) == 2


def test_history_sorts_and_filters_by_type(db, vehicle):
    for day, kind in [(1, "Fren"), (3, "Yağ değişimi"), (2, "YAĞ DEĞİŞİMİ")]:
        maintenance_service.add_record(db, vehicle, record_input(maintenance_type=kind, service_date=date(2026, 1, day)))
    records = vehicle.maintenance_records

    newest_first = maintenance_service.history(records)
    assert [r.service_date.day for r in newest_first] == [3, 2, 1]

    oldest_first = maintenance_service.history(records, order=maintenance_service.OLDEST_FIRST)
    assert [r.service_date.day for r in oldest_first] == [1, 2, 3]

    oil_only = maintenance_service.history(records, maintenance_type="yağ değişimi")
    assert [r.service_date.day for r in oil_only] == [3, 2]

    assert maintenance_service.type_options(records) == ["Fren", "Yağ değişimi"]
