from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.routers.vehicles import DbSession, render_detail, vehicle_or_404
from app.schemas.common import error_messages
from app.schemas.maintenance import MaintenanceIn
from app.services import maintenance_service

router = APIRouter(prefix="/vehicles", tags=["maintenances"])


class MaintenanceForm:
    """Raw form fields; kept as strings so invalid input can be shown back to the user."""

    def __init__(
        self,
        maintenance_type: Annotated[str, Form()] = "",
        maintenance_type_other: Annotated[str, Form()] = "",
        service_date: Annotated[str, Form()] = "",
        odometer_km: Annotated[str, Form()] = "",
        cost: Annotated[str, Form()] = "",
        notes: Annotated[str, Form()] = "",
        next_due_date: Annotated[str, Form()] = "",
        next_due_km: Annotated[str, Form()] = "",
    ) -> None:
        self.values = {
            "maintenance_type": maintenance_type,
            "maintenance_type_other": maintenance_type_other,
            "service_date": service_date,
            "odometer_km": odometer_km,
            "cost": cost,
            "notes": notes,
            "next_due_date": next_due_date,
            "next_due_km": next_due_km,
        }

    @property
    def other_chosen(self) -> bool:
        return self.values["maintenance_type"].strip() == maintenance_service.OTHER_TYPE

    def record_values(self) -> dict[str, str]:
        values = {k: v for k, v in self.values.items() if k != "maintenance_type_other"}
        values["maintenance_type"] = maintenance_service.resolve_type(
            self.values["maintenance_type"], self.values["maintenance_type_other"]
        )
        return values


@router.post("/{vehicle_id}/maintenances", response_class=HTMLResponse)
def add_maintenance(
    request: Request, vehicle_id: int, db: DbSession, form: Annotated[MaintenanceForm, Depends()]
):
    vehicle = vehicle_or_404(db, vehicle_id)
    try:
        data = MaintenanceIn.model_validate(form.record_values(), context={"current_km": vehicle.current_km})
    except ValidationError as exc:
        errors = error_messages(exc)
        if form.other_chosen and "maintenance_type" in errors:
            # The free-text box is where the user has to fix it.
            errors["maintenance_type_other"] = errors.pop("maintenance_type")
        return render_detail(
            request,
            vehicle,
            maintenance_values=form.values,
            maintenance_errors=errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    maintenance_service.add_record(db, vehicle, data)
    return RedirectResponse(f"/vehicles/{vehicle_id}?msg=record_added", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{vehicle_id}/maintenances/{record_id}/delete")
def delete_maintenance(vehicle_id: int, record_id: int, db: DbSession) -> RedirectResponse:
    vehicle = vehicle_or_404(db, vehicle_id)
    record = maintenance_service.get_record(db, vehicle, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bakım kaydı bulunamadı.")
    maintenance_service.delete_record(db, record)
    return RedirectResponse(f"/vehicles/{vehicle_id}?msg=record_deleted", status_code=status.HTTP_303_SEE_OTHER)
