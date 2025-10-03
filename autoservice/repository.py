import sqlite3
from typing import Optional
from autoservice.models import Appointment, Invoice
from datetime import datetime

class AppointmentRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create(self, appointment: Appointment) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """INSERT INTO appointments(client_id, scheduled_at, notes)
            VALUES (?, ?, ?)""", 
            (appointment.client_id, appointment.scheduled_at.isoformat(), appointment.notes)
        )
        return cur.lastrowid

    def get_by_id(self, appointment_id: int) -> Optional[Appointment]:
        cur = self.conn.cursor()
        cur.execute("SELECT id, client_id, scheduled_at, notes FROM appointments WHERE id = ?", (appointment_id,))
        row = cur.fetchone()
        if not row:
            return None
        from datetime import datetime
        return Appointment(id=row[0], client_id=row[1], scheduled_at=datetime.fromisoformat(row[2]), notes=row[3])

class InvoiceRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create(self, invoice: Invoice) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """INSERT INTO invoices(appointment_id, amount, created_at)
            VALUES (?, ?, ?)""", 
            (invoice.appointment_id, invoice.amount, invoice.created_at.isoformat())
        )
        return cur.lastrowid
