import asyncio, io
from datetime import datetime, date, time, timedelta, timezone
from uuid import uuid4
import qrcode
import qrcode.image.svg
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from .config import settings
from .database import initialize_database, SessionLocal, Branch, Service, Ticket, Appointment, StaffUser
from .schemas import AppointmentCreate, TicketCreate, TicketTransition
from .security import hash_password, verify_password, issue_token, require_staff, require_admin

app = FastAPI(title="QueueLess API", version="3.0.0", description="Queue, appointments, analytics and staff management API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class StaffCreate(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=10, max_length=128)
    role: str = Field(default="staff", pattern="^(staff|admin)$")

class AppointmentStatus(BaseModel):
    status: str = Field(pattern="^(booked|confirmed|completed|cancelled)$")

class StaffActivation(BaseModel):
    active: bool

@app.on_event("startup")
def startup():
    initialize_database()

def ticket_json(ticket, db):
    service = db.get(Service, ticket.service_id)
    ahead = db.scalar(select(func.count()).select_from(Ticket).where(Ticket.branch_id == ticket.branch_id, Ticket.status == "waiting", Ticket.created_at < ticket.created_at)) or 0
    return {"id": ticket.id, "number": ticket.number, "customer_name": ticket.customer_name,
            "service_id": ticket.service_id, "service": service.name if service else ticket.service_id,
            "branch_id": ticket.branch_id, "status": ticket.status, "created_at": ticket.created_at,
            "estimated_wait_minutes": ahead * (service.duration_minutes if service else 10), "phone": ticket.phone}

def queue_payload(branch_id):
    with SessionLocal() as db:
        rows = db.scalars(select(Ticket).where(Ticket.branch_id == branch_id).order_by(Ticket.created_at)).all()
        return {"type": "queue.updated", "branch_id": branch_id, "tickets": [ticket_json(t, db) for t in rows]}

@app.get("/health")
def health():
    return {"status": "ok", "environment": settings.app_env, "persistence": "database"}

@app.post("/api/auth/login")
def login(payload: dict):
    email = str(payload.get("email", "")).strip().lower()[:254]
    password = str(payload.get("password", ""))[:256]
    with SessionLocal() as db:
        user = db.scalar(select(StaffUser).where(StaffUser.email == email, StaffUser.active.is_(True)))
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(401, "Email or password is incorrect")
        return {"access_token": issue_token(user.email, user.role), "token_type": "bearer", "expires_in": 28800,
                "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}}

@app.get("/api/auth/me")
def current_user(user: dict = Depends(require_staff)):
    return user

@app.get("/api/staff")
def list_staff(_: dict = Depends(require_admin)):
    with SessionLocal() as db:
        return [{"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "active": u.active}
                for u in db.scalars(select(StaffUser).order_by(StaffUser.full_name)).all()]

@app.post("/api/staff", status_code=201)
def create_staff(payload: StaffCreate, _: dict = Depends(require_admin)):
    email = payload.email.strip().lower()
    with SessionLocal.begin() as db:
        if db.scalar(select(StaffUser).where(StaffUser.email == email)):
            raise HTTPException(409, "A staff account with this email already exists")
        user = StaffUser(id=str(uuid4()), email=email, full_name=payload.full_name.strip(),
                         password_hash=hash_password(payload.password), role=payload.role, active=True)
        db.add(user)
        db.flush()
        return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role, "active": user.active}

@app.patch("/api/staff/{staff_id}/active")
def set_staff_active(staff_id: str, payload: StaffActivation, admin: dict = Depends(require_admin)):
    with SessionLocal.begin() as db:
        user = db.get(StaffUser, staff_id)
        if not user:
            raise HTTPException(404, "Staff member not found")
        if user.id == admin["id"] and not payload.active:
            raise HTTPException(400, "You cannot deactivate your own account")
        if user.role == "admin" and user.active and not payload.active:
            active_admins = db.scalar(select(func.count()).select_from(StaffUser).where(StaffUser.role == "admin", StaffUser.active.is_(True))) or 0
            if active_admins <= 1:
                raise HTTPException(409, "At least one active administrator must remain")
        user.active = payload.active
        return {"id": user.id, "active": user.active}

@app.get("/api/services")
def list_services():
    with SessionLocal() as db:
        return [{"id": s.id, "name": s.name, "duration_minutes": s.duration_minutes, "price": s.price} for s in db.scalars(select(Service).order_by(Service.name)).all()]

@app.post("/api/tickets", status_code=201)
def create_ticket(payload: TicketCreate):
    with SessionLocal.begin() as db:
        service, branch = db.get(Service, payload.service_id), db.get(Branch, payload.branch_id)
        if not service or not branch:
            raise HTTPException(422, "Unknown service or branch")
        count = db.scalar(select(func.count()).select_from(Ticket).where(Ticket.branch_id == payload.branch_id)) or 0
        ticket = Ticket(id=str(uuid4()), number=f"Q-{count + 1:03d}", customer_name=payload.customer_name,
                        service_id=payload.service_id, branch_id=payload.branch_id, status="waiting", phone=payload.phone)
        db.add(ticket); db.flush()
        return ticket_json(ticket, db)

@app.get("/api/queues/{branch_id}")
def get_queue(branch_id: str):
    with SessionLocal() as db:
        rows = db.scalars(select(Ticket).where(Ticket.branch_id == branch_id).order_by(Ticket.created_at)).all()
        tickets = [ticket_json(t, db) for t in rows]
        return {"branch_id": branch_id, "tickets": tickets, "waiting_count": sum(t["status"] == "waiting" for t in tickets)}

@app.post("/api/tickets/{ticket_id}/transition")
def transition_ticket(ticket_id: str, payload: TicketTransition, _: dict = Depends(require_staff)):
    with SessionLocal.begin() as db:
        ticket = db.get(Ticket, ticket_id)
        if not ticket: raise HTTPException(404, "Ticket not found")
        allowed = {"call": ("waiting", "called"), "start": ("called", "serving"), "complete": ("serving", "completed"), "skip": ("waiting", "skipped"), "cancel": ("waiting", "cancelled")}
        old, new = allowed[payload.action]
        if ticket.status != old: raise HTTPException(409, f"Cannot {payload.action} a ticket in {ticket.status} state")
        if payload.action in ("call", "start") and db.scalar(select(func.count()).select_from(Ticket).where(Ticket.branch_id == ticket.branch_id, Ticket.status == "serving")):
            raise HTTPException(409, "A customer is already being served at this branch")
        ticket.status = new; db.flush()
        return ticket_json(ticket, db)

@app.post("/api/appointments", status_code=201)
def create_appointment(payload: AppointmentCreate):
    with SessionLocal.begin() as db:
        if not db.get(Service, payload.service_id) or not db.get(Branch, payload.branch_id):
            raise HTTPException(422, "Unknown service or branch")
        appointment_time = payload.starts_at.replace(tzinfo=timezone.utc) if payload.starts_at.tzinfo is None else payload.starts_at.astimezone(timezone.utc)
        if appointment_time < datetime.now(timezone.utc) - timedelta(minutes=1):
            raise HTTPException(422, "Appointment must be in the future")
        appointment = Appointment(id=str(uuid4()), customer_name=payload.customer_name, service_id=payload.service_id,
                                  branch_id=payload.branch_id, starts_at=payload.starts_at, phone=payload.phone, status="booked")
        db.add(appointment); db.flush()
        return {"id": appointment.id, "customer_name": appointment.customer_name, "service_id": appointment.service_id,
                "branch_id": appointment.branch_id, "starts_at": appointment.starts_at, "status": appointment.status}

@app.get("/api/appointments/{branch_id}")
def list_appointments(branch_id: str, _: dict = Depends(require_staff)):
    with SessionLocal() as db:
        rows = db.scalars(select(Appointment).where(Appointment.branch_id == branch_id).order_by(Appointment.starts_at)).all()
        return [{"id": a.id, "customer_name": a.customer_name, "service_id": a.service_id, "service": db.get(Service, a.service_id).name,
                 "branch_id": a.branch_id, "starts_at": a.starts_at, "status": a.status, "phone": a.phone} for a in rows]

@app.patch("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: str, payload: AppointmentStatus, _: dict = Depends(require_staff)):
    with SessionLocal.begin() as db:
        appointment = db.get(Appointment, appointment_id)
        if not appointment: raise HTTPException(404, "Appointment not found")
        appointment.status = payload.status
        return {"id": appointment.id, "status": appointment.status}

@app.get("/api/analytics/{branch_id}")
def analytics(branch_id: str, _: dict = Depends(require_staff)):
    with SessionLocal() as db:
        today = date.today()
        tickets = db.scalars(select(Ticket).where(Ticket.branch_id == branch_id, func.date(Ticket.created_at) == today.isoformat())).all()
        appointments = db.scalars(select(Appointment).where(Appointment.branch_id == branch_id, func.date(Appointment.starts_at) == today.isoformat())).all()
        counts = {status: sum(t.status == status for t in tickets) for status in ["waiting", "called", "serving", "completed", "skipped", "cancelled"]}
        services = []
        for service in db.scalars(select(Service).order_by(Service.name)).all():
            services.append({"service": service.name, "tickets": sum(t.service_id == service.id for t in tickets)})
        waits = [ticket_json(t, db)["estimated_wait_minutes"] for t in tickets if t.status == "waiting"]
        return {"date": today.isoformat(), "total_tickets": len(tickets), "completed": counts["completed"],
                "waiting": counts["waiting"], "serving": counts["serving"], "appointments": len(appointments),
                "status_breakdown": counts, "services": services, "average_wait_minutes": round(sum(waits) / len(waits)) if waits else 0}

@app.get("/api/branches/{branch_id}/qr")
def branch_qr(branch_id: str):
    with SessionLocal() as db:
        branch = db.get(Branch, branch_id)
        if not branch: raise HTTPException(404, "Branch not found")
    base = settings.frontend_base_url.rstrip("/")
    url = f"{base}/check-in?branch_id={branch_id}"
    factory = qrcode.image.svg.SvgPathImage
    image = qrcode.make(url, image_factory=factory, box_size=8, border=3)
    stream = io.BytesIO(); image.save(stream)
    return Response(content=stream.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=300"})

@app.websocket("/ws/queues/{branch_id}")
async def queue_events(websocket: WebSocket, branch_id: str):
    await websocket.accept()
    try:
        previous = None
        while True:
            payload = queue_payload(branch_id); serialized = str(payload)
            if serialized != previous:
                await websocket.send_json(payload); previous = serialized
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
