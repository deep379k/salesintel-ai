from contextlib import asynccontextmanager
from fastapi import FastAPI
from database.connection import connection
import asyncio
from contextlib import suppress
from automation.worker import run_worker
import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.environ.get('SALESINTEL_DB_ENGINE') == 'mysql':
        with connection() as db:
            db.execute('SELECT 1 FROM automation_settings LIMIT 1')
    else:
      with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            company TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL, value REAL NOT NULL DEFAULT 0, created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            company TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
            phone TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        )""")
        if 'customer_id' not in {row['name'] for row in db.execute('PRAGMA table_info(leads)')}:
            db.execute('ALTER TABLE leads ADD COLUMN customer_id INTEGER REFERENCES customers(id)')
        db.execute("""CREATE TABLE IF NOT EXISTS follow_ups (
            id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER NOT NULL,
            due_at TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY(lead_id) REFERENCES leads(id)
        )""")
        db.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS registration_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires_at INTEGER NOT NULL)')
        db.execute("""CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
            description TEXT NOT NULL, amount REAL NOT NULL, transaction_date TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, channel TEXT NOT NULL,
            status TEXT NOT NULL, start_date TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS knowledge_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        db.execute('CREATE TABLE IF NOT EXISTS automation_settings (id INTEGER PRIMARY KEY CHECK (id=1), enabled INTEGER NOT NULL DEFAULT 0, last_checked_at TEXT)')
        db.execute('INSERT OR IGNORE INTO automation_settings (id, enabled) VALUES (1, 0)')
        db.execute('''CREATE TABLE IF NOT EXISTS automation_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, follow_up_id INTEGER NOT NULL, due_at TEXT NOT NULL,
            created_at TEXT NOT NULL, dismissed_at TEXT, UNIQUE(follow_up_id, due_at)
        )''')
    worker = asyncio.create_task(run_worker())
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker

