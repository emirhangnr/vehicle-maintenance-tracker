import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import BaseModel, ValidationInfo, field_validator

from app.schemas.common import invalid, is_blank, optional_km, required_text

MAX_COST = Decimal("99999999.99")
THOUSANDS_ONLY = re.compile(r"\d{1,3}(\.\d{3})+")
MAX_NOTES_LENGTH = 1000


def _parse_date(value: Any, label: str) -> date | None:
    if is_blank(value):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise invalid(f"{label} geçerli bir tarih olmalıdır.") from None


def _parse_cost(value: Any) -> Decimal | None:
    if is_blank(value):
        return None
    text = str(value).strip().replace(" ", "")
    # Accept Turkish formatting ("1.500,50", "1.500") as well as "1500.50".
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif THOUSANDS_ONLY.fullmatch(text):
        text = text.replace(".", "")
    try:
        cost = Decimal(text)
    except InvalidOperation:
        raise invalid("Maliyet bir sayı olmalıdır.") from None
    if not cost.is_finite():
        raise invalid("Maliyet bir sayı olmalıdır.")
    if cost < 0:
        raise invalid("Maliyet negatif olamaz.")
    if cost > MAX_COST:
        raise invalid("Maliyet çok büyük.")
    if cost != cost.quantize(Decimal("0.01")):
        raise invalid("Maliyet en fazla iki ondalık basamak içerebilir.")
    return cost.quantize(Decimal("0.01"))


class MaintenanceIn(BaseModel):
    """Validated maintenance record data coming from a form. Error messages are user-facing (Turkish).

    Validate with ``context={"current_km": vehicle.current_km}`` to also check the next due
    kilometre against the vehicle's odometer.
    """

    maintenance_type: str
    service_date: date
    odometer_km: int | None = None
    cost: Decimal | None = None
    notes: str | None = None
    next_due_date: date | None = None
    next_due_km: int | None = None

    @field_validator("maintenance_type", mode="before")
    @classmethod
    def check_type(cls, value: Any) -> str:
        return required_text(value, "Bakım tipi", 50)

    @field_validator("service_date", mode="before")
    @classmethod
    def check_service_date(cls, value: Any) -> date:
        parsed = _parse_date(value, "Bakım tarihi")
        if parsed is None:
            raise invalid("Bakım tarihi zorunludur.")
        if parsed > date.today():
            raise invalid("Bakım tarihi bugünden sonra olamaz.")
        return parsed

    @field_validator("odometer_km", mode="before")
    @classmethod
    def check_odometer(cls, value: Any) -> int | None:
        return optional_km(value, "Kilometre")

    @field_validator("cost", mode="before")
    @classmethod
    def check_cost(cls, value: Any) -> Decimal | None:
        return _parse_cost(value)

    @field_validator("notes", mode="before")
    @classmethod
    def check_notes(cls, value: Any) -> str | None:
        if is_blank(value):
            return None
        notes = str(value).strip()
        if len(notes) > MAX_NOTES_LENGTH:
            raise invalid(f"Not en fazla {MAX_NOTES_LENGTH} karakter olabilir.")
        return notes

    @field_validator("next_due_date", mode="before")
    @classmethod
    def check_next_due_date(cls, value: Any, info: ValidationInfo) -> date | None:
        next_due = _parse_date(value, "Sonraki bakım tarihi")
        service_date = info.data.get("service_date")
        if next_due is not None and service_date is not None and next_due < service_date:
            raise invalid("Sonraki bakım tarihi, bakım tarihinden önce olamaz.")
        return next_due

    @field_validator("next_due_km", mode="before")
    @classmethod
    def check_next_due_km(cls, value: Any, info: ValidationInfo) -> int | None:
        next_due_km = optional_km(value, "Sonraki bakım kilometresi")
        if next_due_km is None:
            return None
        # The vehicle's odometer after this record: the higher of its current and the service reading.
        current_km = (info.context or {}).get("current_km")
        readings = [km for km in (current_km, info.data.get("odometer_km")) if km is not None]
        if readings and next_due_km <= max(readings):
            reference = f"{max(readings):,}".replace(",", ".")
            raise invalid(f"Sonraki bakım kilometresi, aracın güncel kilometresinden ({reference} km) büyük olmalıdır.")
        return next_due_km
