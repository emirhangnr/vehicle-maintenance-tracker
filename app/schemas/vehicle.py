from datetime import date
from typing import Any

from pydantic import BaseModel, field_validator

from app.schemas.common import error_messages, invalid, optional_int, optional_non_negative_int, required_text

__all__ = ["MIN_YEAR", "VehicleIn", "error_messages"]

MIN_YEAR = 1950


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
        return required_text(value, "Plaka", 20).upper()

    @field_validator("brand", mode="before")
    @classmethod
    def check_brand(cls, value: Any) -> str:
        return required_text(value, "Marka", 50)

    @field_validator("model", mode="before")
    @classmethod
    def check_model(cls, value: Any) -> str:
        return required_text(value, "Model", 50)

    @field_validator("year", mode="before")
    @classmethod
    def check_year(cls, value: Any) -> int | None:
        year = optional_int(value, "Model yılı")
        max_year = date.today().year + 1
        if year is not None and not MIN_YEAR <= year <= max_year:
            raise invalid(f"Model yılı {MIN_YEAR} ile {max_year} arasında olmalıdır.")
        return year

    @field_validator("current_km", mode="before")
    @classmethod
    def check_current_km(cls, value: Any) -> int:
        return optional_non_negative_int(value, "Kilometre") or 0
