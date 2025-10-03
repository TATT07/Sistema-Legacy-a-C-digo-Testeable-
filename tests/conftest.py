import sqlite3
import pytest
from datetime import datetime, timedelta
from autoservice.repository import AppointmentRepository, InvoiceRepository
from autoservice.email_service import MockEmailService
from autoservice.time_provider import FakeTimeProvider
from autoservice.service import AutoServiceManager

class FakePaymentGateway:
    def __init__(self, should_succeed=True):
        self.should_succeed = should_succeed
        self.charges = []

    def charge(self, amount, client_id):
        self.charges.append((client_id, amount))
        return self.should_succeed

@pytest.fixture
def in_memory_db():
    conn = sqlite3.connect(':memory:')
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('''
        CREATE TABLE clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL
        );
    ''')
    conn.execute('''
        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            scheduled_at TEXT NOT NULL,
            notes TEXT,
            FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
        );
    ''')
    conn.execute('''
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(appointment_id) REFERENCES appointments(id) ON DELETE CASCADE
        );
    ''')
    cur = conn.cursor()
    cur.execute('INSERT INTO clients(name, email) VALUES (?, ?)', ('Alice', 'alice@example.com'))
    conn.commit()
    yield conn
    conn.close()

@pytest.fixture
def repos(in_memory_db):
    appt_repo = AppointmentRepository(in_memory_db)
    inv_repo = InvoiceRepository(in_memory_db)
    return appt_repo, inv_repo

@pytest.fixture
def mock_email():
    return MockEmailService()

@pytest.fixture
def fake_time():
    now = datetime(2025, 1, 1, 10, 0, 0)
    return FakeTimeProvider(now)
