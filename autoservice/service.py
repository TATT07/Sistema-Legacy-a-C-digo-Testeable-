import sqlite3
from autoservice.models import Appointment, Invoice
from datetime import datetime

class AutoServiceManager:
    def __init__(self, time_provider, email_service, appointment_repo, invoice_repo, payment_gateway=None):
        self.time = time_provider
        self.email = email_service
        self.app_repo = appointment_repo
        self.inv_repo = invoice_repo
        self.payment = payment_gateway

    def create_appointment_with_invoice(self, data: dict):
        """Orquesta la creación de cita + factura en una transacción.
        Envía email solo si la transacción se confirma (commit).
        data: {client_id:int, scheduled_at:datetime, notes:str, amount: float, client_email: str}
        """
        conn = self.app_repo.conn 
        try:
            conn.execute('BEGIN')
            appt = Appointment(id=None, client_id=data['client_id'], scheduled_at=data['scheduled_at'], notes=data.get('notes'))
            appt_id = self.app_repo.create(appt)
            inv = Invoice(id=None, appointment_id=appt_id, amount=data['amount'], created_at=self.time.now())
            if self.payment:
                if not self.payment.charge(amount=data['amount'], client_id=data['client_id']):
                    raise RuntimeError('Payment declined')

            inv_id = self.inv_repo.create(inv)
            conn.execute('COMMIT')
        except Exception:
            conn.execute('ROLLBACK')
            raise
        subject = f"Cita confirmada: #{appt_id}"
        body = f"Su cita está programada para {data['scheduled_at']}\nFactura: {inv_id} - ${data['amount']}"
        self.email.send(data['client_email'], subject, body)
        return {'appointment_id': appt_id, 'invoice_id': inv_id}
