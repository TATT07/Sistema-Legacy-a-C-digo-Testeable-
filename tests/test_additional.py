import pytest
from datetime import datetime, timedelta
from autoservice.models import Appointment, Invoice
from autoservice.email_service import MockEmailService, SmtpEmailService
from autoservice.time_provider import FakeTimeProvider, RealTimeProvider

def test_mock_email_service_records_sends(mock_email):
    mock_email.send('bob@example.com', 'Hola', 'Contenido')
    mock_email.send('anna@example.com', 'Segundo', 'Otro')
    assert len(mock_email.sent) == 2
    assert mock_email.sent[0] == ('bob@example.com', 'Hola', 'Contenido')

def test_smtp_placeholder_prints(capsys):
    smtp = SmtpEmailService()
    smtp.send('x@y.com', 'Asunto', 'Cuerpo')
    captured = capsys.readouterr()
    assert 'Sending email to x@y.com' in captured.out

def test_fake_time_provider_returns_fixed_value(fake_time):
    dt = fake_time.now()
    assert isinstance(dt, datetime)
    assert fake_time.now() == dt

def test_real_time_provider_returns_datetime():
    rt = RealTimeProvider()
    now = rt.now()
    assert isinstance(now, datetime)
    assert abs((datetime.now() - now).total_seconds()) < 5

def test_invoice_create_persisted(repos, in_memory_db, fake_time):
    appt_repo, inv_repo = repos

    conn = in_memory_db
    conn.execute('BEGIN')
    appt = Appointment(id=None, client_id=1, scheduled_at=datetime(2025,7,7,9,0), notes='Repo test')
    appt_id = appt_repo.create(appt)
    conn.execute('COMMIT')

    inv = Invoice(id=None, appointment_id=appt_id, amount=10.5, created_at=fake_time.now())
    conn.execute('BEGIN')
    inv_id = inv_repo.create(inv)
    row = conn.execute('SELECT appointment_id, amount FROM invoices WHERE id = ?', (inv_id,)).fetchone()
    assert row is not None
    assert row[0] == appt_id
    assert abs(row[1] - 10.5) < 0.001
    conn.execute('ROLLBACK')  # cleanup

def test_get_by_id_returns_none_when_missing(repos):
    appt_repo, _ = repos
    not_found = appt_repo.get_by_id(99999)
    assert not_found is None

def test_repo_does_not_commit_itself(repos, in_memory_db):
    appt_repo, _ = repos
    conn = in_memory_db
    conn.execute('BEGIN')
    appt = Appointment(id=None, client_id=1, scheduled_at=datetime(2025,8,8,9,0), notes='rollback test')
    appt_id = appt_repo.create(appt)
    conn.execute('ROLLBACK')
    rows = conn.execute('SELECT COUNT(*) FROM appointments WHERE id = ?', (appt_id,)).fetchone()[0]
    assert rows == 0
