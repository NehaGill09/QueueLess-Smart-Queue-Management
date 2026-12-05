from collections import defaultdict
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4
from .schemas import TicketStatus

SERVICES = [
    {"id": "general", "name": "General consultation", "duration_minutes": 8, "price": 35},
    {"id": "dental", "name": "Dental checkup", "duration_minutes": 15, "price": 50},
    {"id": "skin", "name": "Skin consultation", "duration_minutes": 12, "price": 45},
]
class QueueStore:
    """Process-local demo store. Replace with a transactional database repository for production."""
    def __init__(self):
        self.lock = RLock()
        self.tickets: dict[str, dict] = {}
        self.appointments: dict[str, dict] = {}
        self.counters = defaultdict(int)

    def snapshot(self, branch_id: str) -> list[dict]:
        with self.lock:
            rows = [t.copy() for t in self.tickets.values() if t["branch_id"] == branch_id]
            rows.sort(key=lambda t: t["created_at"])
            active = [t for t in rows if t["status"] in (TicketStatus.WAITING, TicketStatus.CALLED, TicketStatus.SERVING)]
            wait = 0
            for ticket in active:
                ticket["estimated_wait_minutes"] = wait
                if ticket["status"] != TicketStatus.SERVING:
                    wait += self.duration(ticket["service_id"])
            return rows

    @staticmethod
    def duration(service_id: str) -> int:
        return next((s["duration_minutes"] for s in SERVICES if s["id"] == service_id), 10)

    def create_ticket(self, payload: dict) -> dict:
        with self.lock:
            branch = payload["branch_id"]
            self.counters[branch] += 1
            number = f"Q-{self.counters[branch]:03d}"
            ticket = {"id": str(uuid4()), "number": number, **payload, "status": TicketStatus.WAITING,
                      "created_at": datetime.now(timezone.utc), "estimated_wait_minutes": 0}
            self.tickets[ticket["id"]] = ticket
            return ticket.copy()

    def transition(self, ticket_id: str, action: str) -> dict:
        with self.lock:
            ticket = self.tickets.get(ticket_id)
            if not ticket:
                raise KeyError("Ticket not found")
            status = ticket["status"]
            allowed = {
                "call": (TicketStatus.WAITING, TicketStatus.CALLED),
                "start": (TicketStatus.CALLED, TicketStatus.SERVING),
                "complete": (TicketStatus.SERVING, TicketStatus.COMPLETED),
                "skip": (TicketStatus.WAITING, TicketStatus.SKIPPED),
                "cancel": (TicketStatus.WAITING, TicketStatus.CANCELLED),
            }
            if action not in allowed or status != allowed[action][0]:
                raise ValueError(f"Cannot {action} a ticket in {status.value} state")
            if action == "call" and any(t["branch_id"] == ticket["branch_id"] and t["status"] == TicketStatus.SERVING for t in self.tickets.values()):
                raise ValueError("A customer is already being served at this branch")
            ticket["status"] = allowed[action][1]
            return ticket.copy()

    def create_appointment(self, payload: dict) -> dict:
        with self.lock:
            appointment = {"id": str(uuid4()), **payload, "status": "booked"}
            self.appointments[appointment["id"]] = appointment
            return appointment.copy()

    def list_appointments(self, branch_id: str) -> list[dict]:
        with self.lock:
            return sorted((a.copy() for a in self.appointments.values() if a["branch_id"] == branch_id), key=lambda a: a["starts_at"])

store = QueueStore()
