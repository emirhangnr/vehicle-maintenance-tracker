"""F4 reminder rules. Pure functions: no database needed."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app.services.reminder_service import OVERDUE, UPCOMING, classify, compute_reminders, latest_per_type

TODAY = date(2026, 12, 12)


def make_vehicle(current_km=50000, records=()):
    return SimpleNamespace(id=1, plate="34 ABC 123", current_km=current_km, maintenance_records=list(records))


def make_record(record_id=1, maintenance_type="Yağ değişimi", service_date=date(2026, 1, 1), due_date=None, due_km=None):
    return SimpleNamespace(
        id=record_id,
        maintenance_type=maintenance_type,
        service_date=service_date,
        next_due_date=due_date,
        next_due_km=due_km,
    )


@pytest.mark.parametrize(
    ("due_date", "due_km", "expected"),
    [
        (TODAY - timedelta(days=1), None, OVERDUE),  # date passed yesterday
        (None, 50000, OVERDUE),  # km reached exactly
        (TODAY + timedelta(days=200), 40000, OVERDUE),  # km passed even though the date is far
        (TODAY, None, UPCOMING),  # due today
        (TODAY + timedelta(days=30), None, UPCOMING),  # last day of the window
        (TODAY + timedelta(days=31), None, None),  # just outside the window
        (None, 50001, None),  # 1 km before the limit, no date
        (None, None, None),  # no next-due information at all
    ],
)
def test_classify_status(due_date, due_km, expected):
    reminder = classify(make_record(due_date=due_date, due_km=due_km), make_vehicle(), TODAY)
    assert (reminder.status if reminder else None) == expected


def test_overdue_reminder_reports_how_far_past_due():
    reminder = classify(make_record(due_date=TODAY - timedelta(days=15), due_km=47500), make_vehicle(), TODAY)
    assert reminder.days_left == -15
    assert reminder.km_left == -2500
    assert reminder.overdue_by_date and reminder.overdue_by_km


def test_only_latest_record_per_type_counts_case_insensitively():
    old_oil = make_record(1, "Yağ değişimi", date(2025, 1, 1), due_date=date(2025, 6, 1))
    new_oil = make_record(2, "  YAĞ DEĞİŞİMİ ", date(2026, 6, 1), due_date=date(2027, 6, 1))
    brakes = make_record(3, "Fren", date(2026, 1, 1), due_date=TODAY + timedelta(days=5))

    assert {r.id for r in latest_per_type([old_oil, new_oil, brakes])} == {2, 3}

    summary = compute_reminders([make_vehicle(records=[old_oil, new_oil, brakes])], TODAY)
    assert summary.overdue == []  # the old oil change was superseded
    assert [r.maintenance_type for r in summary.upcoming] == ["Fren"]


def test_summary_orders_most_urgent_first():
    records = [
        make_record(1, "Fren", due_date=TODAY + timedelta(days=20)),
        make_record(2, "Lastik", due_date=TODAY + timedelta(days=3)),
        make_record(3, "Akü", due_date=TODAY - timedelta(days=2)),
        make_record(4, "Muayene", due_date=TODAY - timedelta(days=40)),
    ]
    summary = compute_reminders([make_vehicle(records=records)], TODAY)
    assert [r.maintenance_type for r in summary.overdue] == ["Muayene", "Akü"]
    assert [r.maintenance_type for r in summary.upcoming] == ["Lastik", "Fren"]
