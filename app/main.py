from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.database import Base, engine
from app.routers import maintenances, vehicles
from app.templating import STATIC_DIR


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Vehicle Maintenance Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(vehicles.router)
app.include_router(maintenances.router)


@app.get("/", include_in_schema=False)
def index() -> RedirectResponse:
    # Temporary until the dashboard page is added in week 4.
    return RedirectResponse("/vehicles")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
