from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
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
        service_date: Annotated[str, Form()] = "",
        odometer_km: Annotated[str, Form()] = "",
        cost: Annotated[str, Form()] = "",
        notes: Annotated[str, Form()] = "",
        next_due_date: Annotated[str, Form()] = "",
        next_due_km: Annotated[str, Form()] = "",
    ) -> None:
        self.values = {
            "maintenance_type": maintenance_type,
            "service_date": service_date,
            "odometer_km": odometer_km,
            "cost": cost,
            "notes": notes,
            "next_due_date": next_due_date,
            "next_due_km": next_due_km,
        }


@router.post("/{vehicle_id}/maintenances", response_class=HTMLResponse)
def add_maintenance(
    request: Request, vehicle_id: int, db: DbSession, form: Annotated[MaintenanceForm, Depends()]
):
    vehicle = vehicle_or_404(db, vehicle_id)
    try:
        data = MaintenanceIn.model_validate(form.values)
    except ValidationError as exc:
        return render_detail(
            request,
            vehicle,
            maintenance_values=form.values,
            maintenance_errors=error_messages(exc),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    maintenance_service.add_record(db, vehicle, data)
    return RedirectResponse(f"/vehicles/{vehicle_id}?msg=record_added", status_code=status.HTTP_303_SEE_OTHER)
