from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator

class TicketStatus(str, Enum):
    WAITING = "waiting"
    CALLED = "called"
    SERVING = "serving"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"

class TicketCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=80)
    service_id: str = Field(min_length=1, max_length=60)
    branch_id: str = Field(default="branch-downtown", min_length=1, max_length=60)
    phone: str | None = Field(default=None, max_length=30)

    @field_validator("customer_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return " ".join(value.split())

class TicketTransition(BaseModel):
    action: str = Field(pattern="^(call|start|complete|skip|cancel)$")

class AppointmentCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=80)
    service_id: str
    branch_id: str = "branch-downtown"
    starts_at: datetime
    phone: str | None = Field(default=None, max_length=30)

class TicketOut(BaseModel):
    id: str
    number: str
    customer_name: str
    service_id: str
    branch_id: str
    status: TicketStatus
    created_at: datetime
    estimated_wait_minutes: int
    phone: str | None = None

class AppointmentOut(BaseModel):
    id: str
    customer_name: str
    service_id: str
    branch_id: str
    starts_at: datetime
    status: str
