import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.config import get_settings
from app.database import Base, engine
from app.logging_config import configure_logging
from app.routers import dashboard, health, maintenances, vehicles
from app.templating import STATIC_DIR, templates

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("app")

# Health probes and static files arrive constantly; they are logged only at DEBUG level.
QUIET_PATH_PREFIXES = ("/health", "/static/")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    # Only the database type is logged, never the connection address.
    logger.info(
        "application started",
        extra={"version": __version__, "environment": settings.app_env, "database": engine.dialect.name},
    )
    yield
    logger.info("application stopped")


app = FastAPI(title="Vehicle Maintenance Tracker", version=__version__, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(vehicles.router)
app.include_router(maintenances.router)


@app.exception_handler(StarletteHTTPException)
async def not_found_page(request: Request, exc: StarletteHTTPException) -> Response:
    """Browsers get a Turkish 404 page; other clients keep FastAPI's JSON response."""
    if exc.status_code == 404 and "text/html" in request.headers.get("accept", ""):
        message = exc.detail if exc.detail != "Not Found" else "Aradığınız sayfa bulunamadı."
        return templates.TemplateResponse(request, "not_found.html", {"message": message}, status_code=404)
    return await http_exception_handler(request, exc)


@app.middleware("http")
async def log_requests(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    started = time.perf_counter()
    path = request.url.path  # path only: query strings and form data are never logged
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request failed",
            extra={"method": request.method, "path": path, "status": 500, "duration_ms": _elapsed_ms(started)},
        )
        raise
    level = logging.DEBUG if path.startswith(QUIET_PATH_PREFIXES) else logging.INFO
    logger.log(
        level,
        "request",
        extra={
            "method": request.method,
            "path": path,
            "status": response.status_code,
            "duration_ms": _elapsed_ms(started),
        },
    )
    return response


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)
