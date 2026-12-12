import logging
import os
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import __version__

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HealthReport:
    database_ok: bool
    version: str
    commit: str | None

    @property
    def healthy(self) -> bool:
        return self.database_ok

    def as_dict(self) -> dict[str, str | None]:
        return {
            "status": "ok" if self.healthy else "error",
            "database": "ok" if self.database_ok else "unreachable",
            "version": self.version,
            "commit": self.commit,
        }


def database_is_reachable(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # Only the exception type is logged: the message may contain the connection address.
        logger.error("database health check failed", extra={"error_type": type(exc).__name__})
        return False
    return True


def running_commit() -> str | None:
    # Render sets RENDER_GIT_COMMIT for every deploy; it is absent locally and in CI.
    commit = os.environ.get("RENDER_GIT_COMMIT")
    return commit[:7] if commit else None


def check_health(db: Session) -> HealthReport:
    return HealthReport(database_ok=database_is_reachable(db), version=__version__, commit=running_commit())
