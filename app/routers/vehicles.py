from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Vehicle
from app.schemas.common import error_messages
from app.schemas.vehicle import VehicleIn
from app.services import maintenance_service, vehicle_service
from app.templating import templates

router = APIRouter(prefix="/vehicles", tags=["vehicles"])

DbSession = Annotated[Session, Depends(get_db)]

FLASH_MESSAGES = {
    "created": "Araç eklendi.",
    "updated": "Araç bilgileri güncellendi.",
    "deleted": "Araç silindi.",
    "record_added": "Bakım kaydı eklendi.",
    "record_deleted": "Bakım kaydı silindi.",
}
DUPLICATE_PLATE = "Bu plakaya sahip bir araç zaten kayıtlı."


class VehicleForm:
    """Raw form fields; kept as strings so invalid input can be shown back to the user."""

    def __init__(
        self,
        plate: Annotated[str, Form()] = "",
        brand: Annotated[str, Form()] = "",
        model: Annotated[str, Form()] = "",
        year: Annotated[str, Form()] = "",
        current_km: Annotated[str, Form()] = "",
    ) -> None:
        self.values = {"plate": plate, "brand": brand, "model": model, "year": year, "current_km": current_km}


def vehicle_or_404(db: Session, vehicle_id: int) -> Vehicle:
    vehicle = vehicle_service.get_vehicle(db, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Araç bulunamadı.")
    return vehicle


def _form_values(vehicle: Vehicle) -> dict[str, str]:
    return {
        "plate": vehicle.plate,
        "brand": vehicle.brand,
        "model": vehicle.model,
        "year": "" if vehicle.year is None else str(vehicle.year),
        "current_km": str(vehicle.current_km),
    }


def _render_list(request: Request, db: Session, values=None, errors=None, status_code: int = 200) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "vehicles/list.html",
        {
            "active_nav": "vehicles",
            "vehicles": vehicle_service.list_vehicles(db),
            "values": values or {},
            "errors": errors or {},
            "message": FLASH_MESSAGES.get(request.query_params.get("msg", "")),
        },
        status_code=status_code,
    )


def render_detail(
    request: Request,
    vehicle: Vehicle,
    values=None,
    errors=None,
    maintenance_values=None,
    maintenance_errors=None,
    status_code: int = 200,
) -> HTMLResponse:
    """Vehicle page: history, add-maintenance form and edit form. Also used by the maintenance router."""
    sort = request.query_params.get("sort", maintenance_service.NEWEST_FIRST)
    if sort not in (maintenance_service.NEWEST_FIRST, maintenance_service.OLDEST_FIRST):
        sort = maintenance_service.NEWEST_FIRST
    type_filter = request.query_params.get("type", "").strip()
    type_options = maintenance_service.type_options(vehicle.maintenance_records)
    selected_type = next(
        (t for t in type_options if type_filter and maintenance_service.type_key(t) == maintenance_service.type_key(type_filter)),
        None,
    )
    return templates.TemplateResponse(
        request,
        "vehicles/detail.html",
        {
            "active_nav": "vehicles",
            "vehicle": vehicle,
            "records": maintenance_service.history(vehicle.maintenance_records, type_filter, sort),
            "record_count": len(vehicle.maintenance_records),
            "type_options": type_options,
            "selected_type": selected_type,
            "sort": sort,
            "type_filter": type_filter,
            "values": values or _form_values(vehicle),
            "vehicle_values": _form_values(vehicle),
            "min_km": vehicle_service.highest_recorded_km(vehicle) or 0,
            "errors": errors or {},
            "maintenance_values": maintenance_values or {"service_date": date.today().isoformat()},
            "other_type": maintenance_service.OTHER_TYPE,
            "today": date.today().isoformat(),
            "maintenance_errors": maintenance_errors or {},
            "maintenance_types": maintenance_service.COMMON_MAINTENANCE_TYPES,
            "message": FLASH_MESSAGES.get(request.query_params.get("msg", "")),
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
def list_vehicles(request: Request, db: DbSession) -> HTMLResponse:
    return _render_list(request, db)


@router.post("", response_class=HTMLResponse)
def create_vehicle(request: Request, db: DbSession, form: Annotated[VehicleForm, Depends()]):
    try:
        data = VehicleIn.model_validate(form.values)
        vehicle_service.create_vehicle(db, data)
    except ValidationError as exc:
        return _render_list(request, db, form.values, error_messages(exc), status.HTTP_400_BAD_REQUEST)
    except vehicle_service.DuplicatePlateError:
        return _render_list(request, db, form.values, {"plate": DUPLICATE_PLATE}, status.HTTP_400_BAD_REQUEST)
    return RedirectResponse("/vehicles?msg=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{vehicle_id}", response_class=HTMLResponse)
def vehicle_detail(request: Request, vehicle_id: int, db: DbSession) -> HTMLResponse:
    return render_detail(request, vehicle_or_404(db, vehicle_id))


@router.post("/{vehicle_id}/edit", response_class=HTMLResponse)
def update_vehicle(request: Request, vehicle_id: int, db: DbSession, form: Annotated[VehicleForm, Depends()]):
    vehicle = vehicle_or_404(db, vehicle_id)
    try:
        data = VehicleIn.model_validate(
            form.values, context={"min_km": vehicle_service.highest_recorded_km(vehicle)}
        )
        vehicle_service.update_vehicle(db, vehicle, data)
    except ValidationError as exc:
        return render_detail(
            request, vehicle, form.values, error_messages(exc), status_code=status.HTTP_400_BAD_REQUEST
        )
    except vehicle_service.DuplicatePlateError:
        return render_detail(
            request, vehicle, form.values, {"plate": DUPLICATE_PLATE}, status_code=status.HTTP_400_BAD_REQUEST
        )
    return RedirectResponse(f"/vehicles/{vehicle_id}?msg=updated", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{vehicle_id}/delete")
def delete_vehicle(vehicle_id: int, db: DbSession) -> RedirectResponse:
    vehicle_service.delete_vehicle(db, vehicle_or_404(db, vehicle_id))
    return RedirectResponse("/vehicles?msg=deleted", status_code=status.HTTP_303_SEE_OTHER)
