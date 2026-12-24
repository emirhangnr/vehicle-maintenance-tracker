from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.schemas.common import MAX_KM, NAME_PATTERN_HTML
from app.schemas.vehicle import MIN_YEAR, NAME_MAX_LENGTH, PLATE_PATTERN_HTML, max_year
from app.services.maintenance_service import split_type

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

templates = Jinja2Templates(directory=APP_DIR / "templates")


def tr_int(value: int | None) -> str:
    """84500 -> '84.500'"""
    return "—" if value is None else f"{value:,}".replace(",", ".")


def tr_money(value: Decimal | None) -> str:
    """Decimal('1850.5') -> '1.850,50'"""
    if value is None:
        return "—"
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def tr_date(value: date | None) -> str:
    """date(2026, 12, 4) -> '04.12.2026'"""
    return "—" if value is None else value.strftime("%d.%m.%Y")


templates.env.filters.update(tr_int=tr_int, tr_money=tr_money, tr_date=tr_date)


def form_limits() -> dict[str, object]:
    """Input limits for HTML form attributes; the same values the schemas enforce on the server."""
    return {
        "min_year": MIN_YEAR,
        "max_year": max_year(),
        "max_km": MAX_KM,
        "name_max_length": NAME_MAX_LENGTH,
        "name_pattern": NAME_PATTERN_HTML,
        "plate_pattern": PLATE_PATTERN_HTML,
    }


templates.env.globals.update(form_limits=form_limits, split_type=split_type)
