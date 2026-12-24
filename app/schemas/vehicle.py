import re
from datetime import date
from typing import Any

from pydantic import BaseModel, ValidationInfo, field_validator

from app.schemas.common import error_messages, invalid, name_text, optional_int, optional_km, required_text

__all__ = ["MIN_YEAR", "VehicleIn", "error_messages", "max_year", "normalize_plate"]

MIN_YEAR = 1950
NAME_MAX_LENGTH = 30

# Turkish plates: province code 01-81, 1-3 letters, then digits whose count depends on the letters
# (1 letter: 4-5 digits, 2 letters: 3-4 digits, 3 letters: 2-3 digits).
_PLATE = re.compile(r"(0[1-9]|[1-7][0-9]|8[01])([A-Z]{1,3})([0-9]{2,5})")
_DIGITS_FOR_LETTERS = {1: (4, 5), 2: (3, 4), 3: (2, 3)}
PLATE_INVALID = "Plaka geçerli bir Türkiye plakası olmalıdır (ör. 34 ABC 123)."
# Browser-side hint for the same rule; the server check above is the authoritative one.
PLATE_PATTERN_HTML = r"\s*(0[1-9]|[1-7][0-9]|8[01])\s*[A-Za-z]{1,3}\s*[0-9]{2,5}\s*"


def max_year() -> int:
    return date.today().year + 1


def normalize_plate(value: Any) -> str:
    text = required_text(value, "Plaka", 20)
    compact = text.replace(" ", "").upper()
    match = _PLATE.fullmatch(compact)
    if match is None:
        raise invalid(PLATE_INVALID)
    province, letters, digits = match.groups()
    low, high = _DIGITS_FOR_LETTERS[len(letters)]
    if not low <= len(digits) <= high:
        raise invalid(PLATE_INVALID)
    return f"{province} {letters} {digits}"


class VehicleIn(BaseModel):
    """Validated vehicle data coming from a form. Error messages are user-facing (Turkish).

    When editing, validate with ``context={"min_km": ...}`` (the highest odometer reading in the
    vehicle's maintenance records) so the odometer cannot be wound back below it.
    """

    plate: str
    brand: str
    model: str
    year: int | None = None
    current_km: int = 0

    @field_validator("plate", mode="before")
    @classmethod
    def check_plate(cls, value: Any) -> str:
        return normalize_plate(value)

    @field_validator("brand", mode="before")
    @classmethod
    def check_brand(cls, value: Any) -> str:
        return name_text(value, "Marka", NAME_MAX_LENGTH)

    @field_validator("model", mode="before")
    @classmethod
    def check_model(cls, value: Any) -> str:
        return name_text(value, "Model", NAME_MAX_LENGTH)

    @field_validator("year", mode="before")
    @classmethod
    def check_year(cls, value: Any) -> int | None:
        year = optional_int(value, "Model yılı")
        if year is not None and not MIN_YEAR <= year <= max_year():
            raise invalid(f"Model yılı {MIN_YEAR} ile {max_year()} arasında olmalıdır.")
        return year

    @field_validator("current_km", mode="before")
    @classmethod
    def check_current_km(cls, value: Any, info: ValidationInfo) -> int:
        km = optional_km(value, "Kilometre") or 0
        min_km = (info.context or {}).get("min_km")
        if min_km is not None and km < min_km:
            reference = f"{min_km:,}".replace(",", ".")
            raise invalid(f"Kilometre, kayıtlı bakımlardaki en yüksek kilometreden ({reference} km) düşük olamaz.")
        return km
