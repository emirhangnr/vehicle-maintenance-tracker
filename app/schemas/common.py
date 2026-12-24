"""Helpers shared by form schemas. Error messages are user-facing (Turkish)."""

import re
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


MAX_KM = 2_000_000

# Letters (including Turkish), digits, spaces and - . / : enough for brand and model names.
NAME_PATTERN = re.compile(r"[0-9A-Za-zÇĞİÖŞÜçğıöşü .\-/]+")
NAME_PATTERN_HTML = r"[0-9A-Za-zÇĞİÖŞÜçğıöşü .\-\/]+"


def name_text(value: Any, label: str, max_length: int) -> str:
    text = required_text(value, label, max_length)
    if not NAME_PATTERN.fullmatch(text):
        raise invalid(f"{label} yalnızca harf, rakam, boşluk ve - . / içerebilir.")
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


def optional_km(value: Any, label: str) -> int | None:
    number = optional_non_negative_int(value, label)
    if number is not None and number > MAX_KM:
        raise invalid(f"{label} en fazla {MAX_KM:,} olabilir.".replace(",", "."))
    return number


def error_messages(exc: ValidationError) -> dict[str, str]:
    """Map a validation error to {field: message} for display next to form inputs."""
    return {str(err["loc"][0]): err["msg"] for err in exc.errors()}
