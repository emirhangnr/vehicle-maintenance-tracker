from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.health_service import check_health

router = APIRouter()


@router.get("/health")
def health(db: Annotated[Session, Depends(get_db)]) -> JSONResponse:
    report = check_health(db)
    return JSONResponse(report.as_dict(), status_code=200 if report.healthy else 503)
