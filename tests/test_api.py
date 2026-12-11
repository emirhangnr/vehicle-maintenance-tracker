"""HTTP endpoints, exercised through FastAPI's test client against the test database."""

from app.models import Vehicle
from app.seed import seed


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_vehicle_redirects_and_lists_it(client, db):
    response = client.post(
        "/vehicles", data={"plate": "41 tst 01", "brand": "Test", "model": "T"}, follow_redirects=False
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/vehicles?msg=created"

    page = client.get(response.headers["location"])
    assert "Araç eklendi." in page.text
    assert "41 TST 01" in page.text
    assert db.query(Vehicle).count() == 1


def test_invalid_vehicle_form_shows_errors_and_keeps_input(client, db):
    response = client.post("/vehicles", data={"plate": "", "brand": "Kalsın", "model": ""})
    assert response.status_code == 400
    assert "Plaka zorunludur." in response.text
    assert "Model zorunludur." in response.text
    assert 'value="Kalsın"' in response.text
    assert db.query(Vehicle).count() == 0


def test_missing_vehicle_returns_404(client):
    assert client.get("/vehicles/999").status_code == 404
    assert client.post("/vehicles/999/delete").status_code == 404


def test_add_maintenance_record_through_form(client, vehicle):
    response = client.post(
        f"/vehicles/{vehicle.id}/maintenances",
        data={"maintenance_type": "Fren", "service_date": "2026-12-01", "odometer_km": "51000", "cost": "2.150,75"},
        follow_redirects=False,
    )
    assert response.status_code == 303

    page = client.get(response.headers["location"])
    assert "Bakım kaydı eklendi." in page.text
    assert "2.150,75" in page.text
    assert "51.000 km" in page.text  # vehicle odometer raised (FR-2.5)


def test_history_filter_by_type(client, vehicle):
    for kind in ["Fren", "Lastik"]:
        client.post(f"/vehicles/{vehicle.id}/maintenances", data={"maintenance_type": kind, "service_date": "2026-12-01"})

    page = client.get(f"/vehicles/{vehicle.id}", params={"type": "Lastik"})
    history = page.text.split("<tbody>")[1].split("</tbody>")[0]
    assert "Lastik" in history
    assert "Fren" not in history


def test_dashboard_and_reminders_show_seed_reminders(client, db):
    seed(db)

    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert "Geciken bakımlar" in dashboard.text
    assert "15 gün geçti" in dashboard.text
    assert "20 gün kaldı" in dashboard.text

    reminders = client.get("/reminders")
    assert "Geciken bakımlar (2)" in reminders.text
    assert "Yaklaşan bakımlar (1)" in reminders.text
