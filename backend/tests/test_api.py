from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_services_available():
    response = client.get("/api/services")
    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {"general", "dental", "skin"}

def test_ticket_lifecycle():
    created = client.post("/api/tickets", json={"customer_name": "Taylor Reed", "service_id": "general", "branch_id": "test-branch"})
    assert created.status_code == 201
    ticket = created.json()
    ticket_id = ticket["id"]
    assert ticket["status"] == "waiting"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "call"}).json()["status"] == "called"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "start"}).json()["status"] == "serving"
    assert client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "complete"}).json()["status"] == "completed"

def test_invalid_transition_conflicts():
    created = client.post("/api/tickets", json={"customer_name": "Morgan Lee", "service_id": "general", "branch_id": "test-invalid"})
    ticket_id = created.json()["id"]
    response = client.post(f"/api/tickets/{ticket_id}/transition", json={"action": "complete"})
    assert response.status_code == 409

def test_unknown_service_rejected():
    response = client.post("/api/tickets", json={"customer_name": "Jamie Doe", "service_id": "unknown"})
    assert response.status_code == 422
