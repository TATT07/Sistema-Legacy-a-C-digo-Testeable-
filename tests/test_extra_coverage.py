import pytest
from datetime import datetime, timedelta
import sqlite3

from autoservice.email_service import EmailService, MockEmailService, SmtpEmailService
from autoservice.time_provider import RealTimeProvider, FakeTimeProvider
from autoservice.models import Appointment, Invoice
from autoservice.repository import AppointmentRepository, InvoiceRepository

def test_base_email_service_raises_not_implemented():
    es = EmailService()
    with pytest.raises(NotImplementedError):
        es.send('a@b.com', 's', 'b')  

def test_mock_email_service_records_multiple_sends():
    m = MockEmailService()
    assert isinstance(m.sent, list) and len(m.sent) == 0
    m.send('one@example.com', 'Hi', 'Body1')
    m.send('two@example.com', 'Hi2', 'Body2')
    assert len(m.sent) == 2
    assert m.sent[0] == ('one@example.com', 'Hi', 'Body1')

def test_smtp_email_service_prints(capsys):
    s = SmtpEmailService()
    s.send('x@y.com', 'Asu', 'Texto')
    captured = capsys.readouterr()
    assert 'Sending email to x@y.com' in captured.out

def test_fake_time_provider_is_fixed():
    fixed = datetime(2025, 1, 1, 0, 0)
    ft = FakeTimeProvider(fixed)
    assert ft.now() == fixed
    assert ft.now() is not None

def test_real_time_provider_returns_datetime_close_to_now():
    rt = RealTimeProvider()
    now = rt.now()
    assert isinstance(now, datetime)
    assert abs((datetime.now() - now).total_seconds()) < 5

def test_repo_get_by_id_and_missing_behavior(tmp_path):
    conn = sqlite3.connect(':memory:')
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('''CREATE TABLE clients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL
                    );''')
    conn.execute('''CREATE TABLE appointments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        client_id INTEGER NOT NULL,
                        scheduled_at TEXT NOT NULL,
                        notes TEXT,
                        FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
                    );''')
    conn.execute('''CREATE TABLE invoices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        appointment_id INTEGER NOT NULL,
                        amount REAL NOT NULL,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(appointment_id) REFERENCES appointments(id) ON DELETE CASCADE
                    );''')
    conn.execute('INSERT INTO clients(name, email) VALUES (?, ?)', ('Seed', 's@e.com'))
    conn.commit()

    appt_repo = AppointmentRepository(conn)
    inv_repo = InvoiceRepository(conn)

    conn.execute('BEGIN')
    appt = Appointment(id=None, client_id=1, scheduled_at=datetime(2025,2,2,9,0), notes='test-get')
    appt_id = appt_repo.create(appt)
    conn.execute('COMMIT')

    fetched = appt_repo.get_by_id(appt_id)
    assert fetched is not None
    assert fetched.id == appt_id
    assert fetched.client_id == 1

    missing = appt_repo.get_by_id(999999)
    assert missing is None

def test_invoice_create_and_rollback_behavior():
    conn = sqlite3.connect(':memory:')
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('''CREATE TABLE clients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL
                    );''')
    conn.execute('''CREATE TABLE appointments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        client_id INTEGER NOT NULL,
                        scheduled_at TEXT NOT NULL,
                        notes TEXT,
                        FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
                    );''')
    conn.execute('''CREATE TABLE invoices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        appointment_id INTEGER NOT NULL,
                        amount REAL NOT NULL,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(appointment_id) REFERENCES appointments(id) ON DELETE CASCADE
                    );''')
    conn.execute('INSERT INTO clients(name, email) VALUES (?, ?)', ('Seed2', 's2@e.com'))
    conn.commit()

    appt_repo = AppointmentRepository(conn)
    inv_repo = InvoiceRepository(conn)

    conn.execute('BEGIN')
    appt = Appointment(id=None, client_id=1, scheduled_at=datetime(2025,3,3,9,0), notes='invtest')
    appt_id = appt_repo.create(appt)
    conn.execute('COMMIT')

    conn.execute('BEGIN')
    inv = Invoice(id=None, appointment_id=appt_id, amount=42.0, created_at=datetime.now())
    inv_id = inv_repo.create(inv)
    conn.execute('ROLLBACK')
    row = conn.execute('SELECT COUNT(*) FROM invoices WHERE id = ?', (inv_id,)).fetchone()[0]
    assert row == 0
