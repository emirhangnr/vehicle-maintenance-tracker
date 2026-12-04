"""Helpers shared by form schemas. Error messages are user-facing (Turkish)."""

from typing import Any

from pydantic import ValidationError
from pydantic_core import PydanticCustomError


def invalid(message: str) -> PydanticCustomError:
    return PydanticCustomError("invalid", message)


def is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def required_text(value: Any, label: str, max_length: int) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise invalid(f"{label} zorunludur.")
    if len(text) > max_length:
        raise invalid(f"{label} en fazla {max_length} karakter olabilir.")
    return text


def optional_int(value: Any, label: str) -> int | None:
    if is_blank(value):
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        raise invalid(f"{label} bir tam sayı olmalıdır.") from None


def optional_non_negative_int(value: Any, label: str) -> int | None:
    number = optional_int(value, label)
    if number is not None and number < 0:
        raise invalid(f"{label} negatif olamaz.")
    return number


def error_messages(exc: ValidationError) -> dict[str, str]:
    """Map a validation error to {field: message} for display next to form inputs."""
    return {str(err["loc"][0]): err["msg"] for err in exc.errors()}
