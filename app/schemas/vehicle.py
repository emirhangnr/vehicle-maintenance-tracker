from datetime import date
from typing import Any

from pydantic import BaseModel, ValidationError, field_validator
from pydantic_core import PydanticCustomError

MIN_YEAR = 1950


def _invalid(message: str) -> PydanticCustomError:
    return PydanticCustomError("invalid", message)


def _required_text(value: Any, label: str, max_length: int) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise _invalid(f"{label} zorunludur.")
    if len(text) > max_length:
        raise _invalid(f"{label} en fazla {max_length} karakter olabilir.")
    return text


def _optional_int(value: Any, label: str) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        raise _invalid(f"{label} bir tam sayı olmalıdır.") from None


class VehicleIn(BaseModel):
    """Validated vehicle data coming from a form. Error messages are user-facing (Turkish)."""

    plate: str
    brand: str
    model: str
    year: int | None = None
    current_km: int = 0

    @field_validator("plate", mode="before")
    @classmethod
    def normalize_plate(cls, value: Any) -> str:
        return _required_text(value, "Plaka", 20).upper()

    @field_validator("brand", mode="before")
    @classmethod
    def check_brand(cls, value: Any) -> str:
        return _required_text(value, "Marka", 50)

    @field_validator("model", mode="before")
    @classmethod
    def check_model(cls, value: Any) -> str:
        return _required_text(value, "Model", 50)

    @field_validator("year", mode="before")
    @classmethod
    def check_year(cls, value: Any) -> int | None:
        year = _optional_int(value, "Model yılı")
        max_year = date.today().year + 1
        if year is not None and not MIN_YEAR <= year <= max_year:
            raise _invalid(f"Model yılı {MIN_YEAR} ile {max_year} arasında olmalıdır.")
        return year

    @field_validator("current_km", mode="before")
    @classmethod
    def check_current_km(cls, value: Any) -> int:
        km = _optional_int(value, "Kilometre")
        if km is not None and km < 0:
            raise _invalid("Kilometre negatif olamaz.")
        return km or 0


def error_messages(exc: ValidationError) -> dict[str, str]:
    """Map a validation error to {field: message} for display next to form inputs."""
    return {str(err["loc"][0]): err["msg"] for err in exc.errors()}
