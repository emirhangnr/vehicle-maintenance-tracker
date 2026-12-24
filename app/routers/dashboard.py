from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.routers.vehicles import DbSession
from app.services import reminder_service, vehicle_service
from app.templating import templates

router = APIRouter(tags=["reminders"])

DASHBOARD_PREVIEW = 5


# HEAD is accepted too: Render and uptime checkers probe the home page with it.
@router.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
def dashboard(request: Request, db: DbSession) -> HTMLResponse:
    summary = reminder_service.get_reminders(db)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "active_nav": "dashboard",
            "vehicle_count": len(vehicle_service.list_vehicles(db)),
            "summary": summary,
            "preview": DASHBOARD_PREVIEW,
        },
    )


@router.get("/reminders", response_class=HTMLResponse)
def reminders(request: Request, db: DbSession) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "reminders.html",
        {
            "active_nav": "reminders",
            "summary": reminder_service.get_reminders(db),
            "window_days": reminder_service.UPCOMING_WINDOW_DAYS,
        },
    )
