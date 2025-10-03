from dataclasses import dataclass
from datetime import datetime

@dataclass
class Appointment:
    id: int | None
    client_id: int
    scheduled_at: datetime
    notes: str | None = None

@dataclass
class Invoice:
    id: int | None
    appointment_id: int
    amount: float
    created_at: datetime
