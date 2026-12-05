import asyncio
from collections import defaultdict
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .schemas import AppointmentCreate, TicketCreate, TicketTransition
from .store import SERVICES, store

app = FastAPI(title="QueueLess API", version="1.0.0", description="Smart queue and appointment management API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
connections: dict[str, set[WebSocket]] = defaultdict(set)

async def broadcast(branch_id: str) -> None:
    stale = []
    payload = {"type": "queue.updated", "branch_id": branch_id, "tickets": store.snapshot(branch_id)}
    for socket in connections[branch_id]:
        try:
            await socket.send_json(payload)
        except Exception:
            stale.append(socket)
    for socket in stale:
        connections[branch_id].discard(socket)

@app.get("/health")
def health():
    return {"status": "ok", "environment": settings.app_env, "persistence": "in-memory-demo"}

@app.get("/api/services")
def list_services():
    return SERVICES

@app.post("/api/tickets", status_code=201)
async def create_ticket(payload: TicketCreate):
    if payload.service_id not in {s["id"] for s in SERVICES}:
        raise HTTPException(422, "Unknown service")
    ticket = store.create_ticket(payload.model_dump())
    await broadcast(ticket["branch_id"])
    return ticket

@app.get("/api/queues/{branch_id}")
def get_queue(branch_id: str):
    tickets = store.snapshot(branch_id)
    return {"branch_id": branch_id, "tickets": tickets, "waiting_count": sum(t["status"].value == "waiting" for t in tickets)}

@app.post("/api/tickets/{ticket_id}/transition")
async def transition_ticket(ticket_id: str, payload: TicketTransition):
    try:
        ticket = store.transition(ticket_id, payload.action)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    await broadcast(ticket["branch_id"])
    return ticket

@app.post("/api/appointments", status_code=201)
async def create_appointment(payload: AppointmentCreate):
    if payload.service_id not in {s["id"] for s in SERVICES}:
        raise HTTPException(422, "Unknown service")
    appointment = store.create_appointment(payload.model_dump())
    return appointment

@app.get("/api/appointments/{branch_id}")
def list_appointments(branch_id: str):
    return store.list_appointments(branch_id)

@app.websocket("/ws/queues/{branch_id}")
async def queue_events(websocket: WebSocket, branch_id: str):
    await websocket.accept()
    connections[branch_id].add(websocket)
    try:
        await websocket.send_json({"type": "queue.snapshot", "branch_id": branch_id, "tickets": store.snapshot(branch_id)})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connections[branch_id].discard(websocket)
