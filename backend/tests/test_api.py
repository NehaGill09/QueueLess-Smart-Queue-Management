import pytest
from fastapi.testclient import TestClient
from app.main import app

BRANCH = "branch-downtown"

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client

def staff_headers(client, email="admin@queueless.local", password="ChangeThisLocalPassword!"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}

def test_health_and_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["persistence"] == "database"

def test_services_available(client):
    response = client.get("/api/services")
    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {"general", "dental", "skin"}

def test_staff_authentication_required(client):
    created = client.post("/api/tickets", json={"customer_name": "Taylor Reed", "service_id": "general"})
    assert created.status_code == 201
    response = client.post(f"/api/tickets/{created.json()['id']}/transition", json={"action": "call"})
    assert response.status_code == 401

def test_ticket_lifecycle(client):
    headers = staff_headers(client)
    created = client.post("/api/tickets", json={"customer_name": "Taylor Reed", "service_id": "general", "branch_id": BRANCH})
    assert created.status_code == 201
    ticket_id = created.json()["id"]
    assert created.json()["status"] == "waiting"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "call"}, headers=headers).json()["status"] == "called"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "start"}, headers=headers).json()["status"] == "serving"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "complete"}, headers=headers).json()["status"] == "completed"

def test_invalid_transition_conflicts(client):
    headers = staff_headers(client)
    created = client.post("/api/tickets", json={"customer_name": "Morgan Lee", "service_id": "general", "branch_id": BRANCH})
    ticket_id = created.json()["id"]
    response = client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "complete"}, headers=headers)
    assert response.status_code == 409

def test_unknown_service_rejected(client):
    response = client.post("/api/tickets", json={"customer_name": "Jamie Doe", "service_id": "unknown"})
    assert response.status_code == 422

def test_staff_management_and_role_permissions(client):
    admin = staff_headers(client)
    created = client.post("/api/staff", headers=admin, json={
        "email": "frontdesk@example.test", "full_name": "Front Desk", "password": "TemporaryPass123", "role": "staff"
    })
    assert created.status_code == 201
    assert created.json()["role"] == "staff"
    staff = staff_headers(client, "frontdesk@example.test", "TemporaryPass123")
    assert client.get("/api/auth/me", headers=staff).json()["role"] == "staff"
    assert client.get("/api/staff", headers=staff).status_code == 403
    assert client.get("/api/staff", headers=admin).status_code == 200

def test_appointments_analytics_and_qr(client):
    headers = staff_headers(client)
    from datetime import datetime, timedelta, timezone
    starts_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    created = client.post("/api/appointments", json={
        "customer_name": "Appointment Guest", "service_id": "dental", "branch_id": BRANCH, "starts_at": starts_at
    })
    assert created.status_code == 201
    appointment_id = created.json()["id"]
    listed = client.get(f"/api/appointments/{BRANCH}", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == appointment_id for item in listed.json())
    changed = client.patch(f"/api/appointments/{appointment_id}", headers=headers, json={"status": "confirmed"})
    assert changed.status_code == 200
    assert changed.json()["status"] == "confirmed"
    analytics = client.get(f"/api/analytics/{BRANCH}", headers=headers)
    assert analytics.status_code == 200
    assert "status_breakdown" in analytics.json()
    qr = client.get(f"/api/branches/{BRANCH}/qr")
    assert qr.status_code == 200
    assert "image/svg+xml" in qr.headers["content-type"]
    assert b"<svg" in qr.content
