"""Maintenance reminders (F4).

The rules live in pure functions that take plain objects and a date, so they can be
tested without a database. `get_reminders` is the thin layer that loads data for them.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Vehicle

UPCOMING_WINDOW_DAYS = 30

OVERDUE = "overdue"
UPCOMING = "upcoming"


class RecordLike(Protocol):
    id: int
    maintenance_type: str
    service_date: date
    next_due_date: date | None
    next_due_km: int | None


class VehicleLike(Protocol):
    id: int
    plate: str
    current_km: int
    maintenance_records: list


@dataclass(frozen=True)
class Reminder:
    vehicle_id: int
    plate: str
    maintenance_type: str
    next_due_date: date | None
    next_due_km: int | None
    current_km: int
    status: str
    days_left: int | None  # negative when the due date has passed
    km_left: int | None  # negative when the due km has been passed

    @property
    def overdue_by_date(self) -> bool:
        return self.days_left is not None and self.days_left < 0

    @property
    def overdue_by_km(self) -> bool:
        return self.km_left is not None and self.km_left <= 0


@dataclass
class ReminderSummary:
    overdue: list[Reminder] = field(default_factory=list)
    upcoming: list[Reminder] = field(default_factory=list)


def _type_key(maintenance_type: str) -> str:
    # str.lower() maps "İ" to "i" + combining dot; apply Turkish casing first so "DEĞİŞİMİ" == "değişimi".
    text = " ".join(maintenance_type.split()).replace("İ", "i").replace("I", "ı")
    return text.lower()


def latest_per_type(records: Iterable[RecordLike]) -> list[RecordLike]:
    """Keep only the most recent record of each maintenance type (case and spacing ignored)."""
    latest: dict[str, RecordLike] = {}
    for record in records:
        key = _type_key(record.maintenance_type)
        current = latest.get(key)
        if current is None or (record.service_date, record.id) > (current.service_date, current.id):
            latest[key] = record
    return list(latest.values())


def classify(
    record: RecordLike, vehicle: VehicleLike, today: date, window_days: int = UPCOMING_WINDOW_DAYS
) -> Reminder | None:
    """Return a reminder if the record is overdue or due within the window, otherwise None."""
    if record.next_due_date is None and record.next_due_km is None:
        return None

    days_left = None if record.next_due_date is None else (record.next_due_date - today).days
    km_left = None if record.next_due_km is None else record.next_due_km - vehicle.current_km

    if (days_left is not None and days_left < 0) or (km_left is not None and km_left <= 0):
        status = OVERDUE
    elif days_left is not None and days_left <= window_days:
        status = UPCOMING
    else:
        return None

    return Reminder(
        vehicle_id=vehicle.id,
        plate=vehicle.plate,
        maintenance_type=record.maintenance_type,
        next_due_date=record.next_due_date,
        next_due_km=record.next_due_km,
        current_km=vehicle.current_km,
        status=status,
        days_left=days_left,
        km_left=km_left,
    )


def compute_reminders(
    vehicles: Iterable[VehicleLike], today: date, window_days: int = UPCOMING_WINDOW_DAYS
) -> ReminderSummary:
    summary = ReminderSummary()
    for vehicle in vehicles:
        for record in latest_per_type(vehicle.maintenance_records):
            reminder = classify(record, vehicle, today, window_days)
            if reminder is None:
                continue
            (summary.overdue if reminder.status == OVERDUE else summary.upcoming).append(reminder)

    far_future = today + timedelta(days=36500)
    # Most overdue first; soonest upcoming first.
    summary.overdue.sort(key=lambda r: (r.next_due_date or far_future, r.km_left if r.km_left is not None else 0))
    summary.upcoming.sort(key=lambda r: r.next_due_date or far_future)
    return summary


def get_reminders(db: Session, today: date | None = None) -> ReminderSummary:
    vehicles = db.scalars(select(Vehicle).options(selectinload(Vehicle.maintenance_records)))
    return compute_reminders(vehicles, today or date.today())
