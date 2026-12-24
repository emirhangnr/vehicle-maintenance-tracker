"""HTTP endpoints, exercised through FastAPI's test client against the test database."""

import re

from app.models import MaintenanceRecord, Vehicle
from app.seed import seed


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
    assert re.search(r"Geciken bakımlar <span[^>]*>2</span>", reminders.text)
    assert re.search(r"Yaklaşan bakımlar <span[^>]*>1</span>", reminders.text)


def test_head_request_on_home_page_is_allowed(client):
    assert client.head("/").status_code == 200


def test_other_maintenance_type_uses_free_text(client, vehicle):
    client.post(
        f"/vehicles/{vehicle.id}/maintenances",
        data={"maintenance_type": "Diğer", "maintenance_type_other": "Klima bakımı", "service_date": "2026-12-01"},
    )
    page = client.get(f"/vehicles/{vehicle.id}")
    history = page.text.split("<tbody>")[1].split("</tbody>")[0]
    assert "Klima bakımı" in history
    assert "Diğer" not in history


def test_other_maintenance_type_without_text_shows_error_on_text_box(client, vehicle):
    response = client.post(
        f"/vehicles/{vehicle.id}/maintenances", data={"maintenance_type": "Diğer", "service_date": "2026-12-01"}
    )
    assert response.status_code == 400
    assert "Bakım tipi zorunludur." in response.text.split('id="other-type-field"')[1]


def test_next_due_km_must_be_above_vehicle_odometer(client, vehicle):
    response = client.post(
        f"/vehicles/{vehicle.id}/maintenances",
        data={"maintenance_type": "Fren", "service_date": "2026-12-01", "next_due_km": "40000"},
    )
    assert response.status_code == 400
    assert "güncel kilometresinden (50.000 km) büyük olmalıdır" in response.text


def test_delete_maintenance_record(client, db, vehicle):
    client.post(f"/vehicles/{vehicle.id}/maintenances", data={"maintenance_type": "Fren", "service_date": "2026-12-01"})
    record_id = db.query(MaintenanceRecord).one().id

    response = client.post(f"/vehicles/{vehicle.id}/maintenances/{record_id}/delete", follow_redirects=False)
    assert response.status_code == 303
    assert "Bakım kaydı silindi." in client.get(response.headers["location"]).text
    assert db.query(MaintenanceRecord).count() == 0


def test_delete_maintenance_record_of_another_vehicle_returns_404(client, db, vehicle):
    client.post(f"/vehicles/{vehicle.id}/maintenances", data={"maintenance_type": "Fren", "service_date": "2026-12-01"})
    record_id = db.query(MaintenanceRecord).one().id
    other = Vehicle(plate="06 XYZ 456", brand="X", model="Y")
    db.add(other)
    db.commit()

    assert client.post(f"/vehicles/{other.id}/maintenances/{record_id}/delete").status_code == 404
    assert db.query(MaintenanceRecord).count() == 1


def test_form_constraint_attributes_are_rendered_unescaped(client, vehicle):
    # Escaped quotes (&#34;) would turn the attributes into garbage and block every input in the browser.
    for page in (client.get("/vehicles"), client.get(f"/vehicles/{vehicle.id}")):
        assert "&#34;" not in page.text
    assert 'maxlength="12" class="plate-input"' in client.get("/vehicles").text


def test_new_vehicle_dialog_reopens_with_errors_after_invalid_submit(client):
    def dialog_tag(html: str) -> str:
        return re.search(r'<dialog[^>]*id="new-vehicle"[^>]*>', html).group(0)

    assert "data-open-on-load" not in dialog_tag(client.get("/vehicles").text)

    response = client.post("/vehicles", data={"plate": "xx", "brand": "A", "model": "B"})

    assert response.status_code == 400
    assert "data-open-on-load" in dialog_tag(response.text)


def test_vehicle_list_has_add_form_only_in_dialog(client):
    page = client.get("/vehicles").text
    assert page.count('id="new-vehicle"') == 1
    assert page.count('action="/vehicles"') == 1
    assert page.index("<dialog") > page.index("<main")


def test_maintenance_form_is_in_a_dialog_that_reopens_with_errors(client, vehicle):
    def dialog_tag(html: str) -> str:
        return re.search(r'<dialog[^>]*id="new-maintenance"[^>]*>', html).group(0)

    page = client.get(f"/vehicles/{vehicle.id}").text
    assert page.count(f'action="/vehicles/{vehicle.id}/maintenances"') == 1
    assert "data-open-on-load" not in dialog_tag(page)

    response = client.post(f"/vehicles/{vehicle.id}/maintenances", data={"service_date": "2026-12-01"})
    assert response.status_code == 400
    assert "data-open-on-load" in dialog_tag(response.text)


def test_missing_vehicle_shows_turkish_page_to_browsers(client):
    response = client.get("/vehicles/999", headers={"Accept": "text/html"})
    assert response.status_code == 404
    assert "Araç bulunamadı." in response.text
    assert "Araçlara dön" in response.text

    assert client.get("/no-such-page", headers={"Accept": "text/html"}).status_code == 404
    assert client.get("/vehicles/999").json() == {"detail": "Araç bulunamadı."}


def test_edit_vehicle_rejects_odometer_below_records_and_reopens_dialog(client, vehicle):
    client.post(
        f"/vehicles/{vehicle.id}/maintenances",
        data={"maintenance_type": "Fren", "service_date": "2026-12-01", "odometer_km": "55000"},
    )
    response = client.post(
        f"/vehicles/{vehicle.id}/edit",
        data={"plate": "34 ABC 123", "brand": "Örnek", "model": "A", "current_km": "1000"},
    )
    assert response.status_code == 400
    assert "(55.000 km) düşük olamaz" in response.text
    edit_dialog = re.search(r'<dialog[^>]*id="edit-vehicle"[^>]*>', response.text).group(0)
    assert "data-open-on-load" in edit_dialog


def test_edit_dialog_resets_to_saved_vehicle_values(client, vehicle):
    page = client.get(f"/vehicles/{vehicle.id}").text
    edit_form = page.split('id="edit-vehicle"')[1].split("</dialog>")[0]
    assert 'data-reset-value="34 ABC 123"' in edit_form
    assert 'data-reset-value="50000"' in edit_form
