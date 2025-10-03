import pytest
from datetime import datetime
from autoservice.models import Appointment, Invoice
from autoservice.service import AutoServiceManager
from autoservice.time_provider import FakeTimeProvider
from autoservice.email_service import MockEmailService

def test_insert_appointment_persisted(repos, in_memory_db):
    appt_repo, inv_repo = repos
    conn = in_memory_db
    conn.execute('BEGIN')
    from datetime import datetime
    appt = Appointment(id=None, client_id=1, scheduled_at=datetime(2025,2,2,9,0), notes='Cambio de aceite')
    appt_id = appt_repo.create(appt)
    row = conn.execute('SELECT client_id, scheduled_at, notes FROM appointments WHERE id = ?', (appt_id,)).fetchone()
    assert row[0] == 1
    assert 'Cambio de aceite' in row[2]
    conn.execute('ROLLBACK')  

def test_fk_constraint_fails_for_nonexistent_client(repos, in_memory_db):
    appt_repo, inv_repo = repos
    appt = Appointment(id=None, client_id=9999, scheduled_at=datetime(2025,3,3,9,0), notes='Cliente inexistente')
    with pytest.raises(Exception):
        appt_repo.create(appt)

def test_transaction_rollback_on_invoice_failure(repos, in_memory_db, mock_email, fake_time):
    appt_repo, inv_repo = repos
    fake_payment = type('P', (), {'charge': lambda *a, **k: True})()  # payment ok for charge, but we force invoice error later
    original_create = inv_repo.create
    def failing_create(invoice):
        raise RuntimeError('DB failure when creating invoice')
    inv_repo.create = failing_create
    manager = AutoServiceManager(time_provider=fake_time, email_service=mock_email, appointment_repo=appt_repo, invoice_repo=inv_repo, payment_gateway=fake_payment)
    data = {'client_id': 1, 'scheduled_at': datetime(2025,4,4,9,0), 'notes': 'Transacción compuesta', 'amount': 100.0, 'client_email': 'alice@example.com'}
    with pytest.raises(RuntimeError):
        manager.create_appointment_with_invoice(data)
    rows = in_memory_db.execute('SELECT COUNT(*) FROM appointments').fetchone()[0]
    assert rows == 0

def test_email_sent_after_commit(repos, in_memory_db, mock_email, fake_time):
    appt_repo, inv_repo = repos
    fake_payment = type('P', (), {'charge': lambda *a, **k: True})()
    manager = AutoServiceManager(time_provider=fake_time, email_service=mock_email, appointment_repo=appt_repo, invoice_repo=inv_repo, payment_gateway=fake_payment)
    data = {'client_id': 1, 'scheduled_at': datetime(2025,5,5,9,0), 'notes': 'Enviar email', 'amount': 50.0, 'client_email': 'alice@example.com'}
    result = manager.create_appointment_with_invoice(data)
    assert 'appointment_id' in result and 'invoice_id' in result
    assert len(mock_email.sent) == 1
    to, subject, body = mock_email.sent[0]
    assert to == 'alice@example.com'
    assert 'Cita confirmada' in subject

def test_fake_payment_gateway_behavior(repos, in_memory_db, mock_email, fake_time):
    appt_repo, inv_repo = repos
    class FakeGateway:
        def __init__(self, ok):
            self.ok = ok
            self.charges = []
        def charge(self, amount, client_id):
            self.charges.append((client_id, amount))
            return self.ok
    gateway_fail = FakeGateway(ok=False)
    manager = AutoServiceManager(time_provider=fake_time, email_service=mock_email, appointment_repo=appt_repo, invoice_repo=inv_repo, payment_gateway=gateway_fail)
    data = {'client_id': 1, 'scheduled_at': datetime(2025,6,6,9,0), 'notes': 'Pago rechazado', 'amount': 999.0, 'client_email': 'alice@example.com'}
    with pytest.raises(RuntimeError):
        manager.create_appointment_with_invoice(data)
    assert gateway_fail.charges[0] == (1, 999.0)
