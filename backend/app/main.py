import asyncio
from uuid import uuid4
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from .config import settings
from .database import initialize_database, SessionLocal, Branch, Service, Ticket, Appointment
from .schemas import AppointmentCreate, TicketCreate, TicketTransition
from .security import verify_admin, issue_token, require_staff

app = FastAPI(title="QueueLess API", version="2.0.0", description="Persistent queue and appointment management API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    initialize_database()

def ticket_json(ticket, db):
    service = db.get(Service, ticket.service_id)
    ahead = db.scalar(select(func.count()).select_from(Ticket).where(
        Ticket.branch_id == ticket.branch_id, Ticket.status == "waiting",
        Ticket.created_at < ticket.created_at
    )) or 0
    return {"id": ticket.id, "number": ticket.number, "customer_name": ticket.customer_name,
            "service_id": ticket.service_id, "service": service.name if service else ticket.service_id,
            "branch_id": ticket.branch_id, "status": ticket.status,
            "created_at": ticket.created_at, "estimated_wait_minutes": ahead * (service.duration_minutes if service else 10),
            "phone": ticket.phone}

def queue_payload(branch_id):
    with SessionLocal() as db:
        rows = db.scalars(select(Ticket).where(Ticket.branch_id == branch_id).order_by(Ticket.created_at)).all()
        tickets = [ticket_json(t, db) for t in rows]
        return {"type": "queue.updated", "branch_id": branch_id, "tickets": tickets}

@app.get("/health")
def health():
    return {"status": "ok", "environment": settings.app_env, "persistence": "database"}

@app.post("/api/auth/login")
def login(payload: dict):
    email = str(payload.get("email", ""))[:254]
    password = str(payload.get("password", ""))[:256]
    if not verify_admin(email, password):
        raise HTTPException(401, "Email or password is incorrect")
    return {"access_token": issue_token(email), "token_type": "bearer", "expires_in": 28800, "user": {"email": email, "role": "admin"}}

@app.get("/api/auth/me")
def current_user(subject: str = Depends(require_staff)):
    return {"email": subject, "role": "admin"}

@app.get("/api/services")
def list_services():
    with SessionLocal() as db:
        return [{"id": s.id, "name": s.name, "duration_minutes": s.duration_minutes, "price": s.price}
                for s in db.scalars(select(Service).order_by(Service.name)).all()]

@app.post("/api/tickets", status_code=201)
async def create_ticket(payload: TicketCreate):
    with SessionLocal.begin() as db:
        service = db.get(Service, payload.service_id)
        branch = db.get(Branch, payload.branch_id)
        if not service or not branch:
            raise HTTPException(422, "Unknown service or branch")
        count = db.scalar(select(func.count()).select_from(Ticket).where(Ticket.branch_id == payload.branch_id)) or 0
        ticket = Ticket(id=str(uuid4()), number=f"Q-{count + 1:03d}", customer_name=payload.customer_name,
                        service_id=payload.service_id, branch_id=payload.branch_id, status="waiting", phone=payload.phone)
        db.add(ticket)
        db.flush()
        result = ticket_json(ticket, db)
    return result

@app.get("/api/queues/{branch_id}")
def get_queue(branch_id: str):
    with SessionLocal() as db:
        rows = db.scalars(select(Ticket).where(Ticket.branch_id == branch_id).order_by(Ticket.created_at)).all()
        tickets = [ticket_json(t, db) for t in rows]
        return {"branch_id": branch_id, "tickets": tickets, "waiting_count": sum(t["status"] == "waiting" for t in tickets)}

@app.post("/api/tickets/{ticket_id}/transition")
async def transition_ticket(ticket_id: str, payload: TicketTransition, subject: str = Depends(require_staff)):
    with SessionLocal.begin() as db:
        ticket = db.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(404, "Ticket not found")
        allowed = {"call": ("waiting", "called"), "start": ("called", "serving"),
                   "complete": ("serving", "completed"), "skip": ("waiting", "skipped"),
                   "cancel": ("waiting", "cancelled")}
        old, new = allowed[payload.action]
        if ticket.status != old:
            raise HTTPException(409, f"Cannot {payload.action} a ticket in {ticket.status} state")
        if payload.action in ("call", "start") and db.scalar(select(func.count()).select_from(Ticket).where(
            Ticket.branch_id == ticket.branch_id, Ticket.status == "serving")):
            raise HTTPException(409, "A customer is already being served at this branch")
        ticket.status = new
        db.flush()
        result = ticket_json(ticket, db)
    return result

@app.post("/api/appointments", status_code=201)
def create_appointment(payload: AppointmentCreate):
    with SessionLocal.begin() as db:
        if not db.get(Service, payload.service_id) or not db.get(Branch, payload.branch_id):
            raise HTTPException(422, "Unknown service or branch")
        appointment = Appointment(id=str(uuid4()), customer_name=payload.customer_name, service_id=payload.service_id,
                                  branch_id=payload.branch_id, starts_at=payload.starts_at, phone=payload.phone, status="booked")
        db.add(appointment)
        db.flush()
        return {"id": appointment.id, "customer_name": appointment.customer_name, "service_id": appointment.service_id,
                "branch_id": appointment.branch_id, "starts_at": appointment.starts_at, "status": appointment.status}

@app.get("/api/appointments/{branch_id}")
def list_appointments(branch_id: str, subject: str = Depends(require_staff)):
    with SessionLocal() as db:
        rows = db.scalars(select(Appointment).where(Appointment.branch_id == branch_id).order_by(Appointment.starts_at)).all()
        return [{"id": a.id, "customer_name": a.customer_name, "service_id": a.service_id,
                 "branch_id": a.branch_id, "starts_at": a.starts_at, "status": a.status} for a in rows]

@app.websocket("/ws/queues/{branch_id}")
async def queue_events(websocket: WebSocket, branch_id: str):
    await websocket.accept()
    try:
        previous = None
        while True:
            payload = queue_payload(branch_id)
            serialized = str(payload)
            if serialized != previous:
                await websocket.send_json(payload)
                previous = serialized
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
