import sqlite3
import unittest
import asyncio
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from automation.reminders import create_due_reminders, list_reminders
from automation.worker import run_check
from database.schema import lifespan
from database.connection import connection


class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE leads (id INTEGER PRIMARY KEY, name TEXT, company TEXT)')
        self.db.execute('CREATE TABLE follow_ups (id INTEGER PRIMARY KEY, lead_id INTEGER, due_at TEXT, note TEXT, status TEXT)')
        self.db.execute('CREATE TABLE automation_reminders (id INTEGER PRIMARY KEY, follow_up_id INTEGER, due_at TEXT, created_at TEXT, dismissed_at TEXT, UNIQUE(follow_up_id, due_at))')
        self.db.execute("INSERT INTO leads VALUES (1, 'A', 'Co')")
        self.db.executemany('INSERT INTO follow_ups VALUES (?, 1, ?, ?, ?)', [
            (1, '2026-01-01T11:00:00+00:00', 'Call', 'Pending'),
            (2, '2026-01-01T18:00:00+05:30', 'Later', 'Pending'),
            (3, 'invalid', '', 'Pending'),
            (4, '2026-01-01T11:00:00', '', 'Pending'),
            (5, '2026-01-01T11:00:00+00:00', '', 'Completed'),
        ])
        self.now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def test_due_reminders_are_deduplicated_and_dismissed(self):
        self.assertEqual(create_due_reminders(self.db, self.now), 1)
        self.assertEqual(create_due_reminders(self.db, self.now), 0)
        reminders = list_reminders(self.db)
        self.assertEqual([item['follow_up_id'] for item in reminders], [1])
        self.db.execute("UPDATE automation_reminders SET dismissed_at='now' WHERE id=?", (reminders[0]['id'],))
        self.assertEqual(create_due_reminders(self.db, self.now), 0)
        self.assertEqual(list_reminders(self.db), [])

    def test_reschedule_and_completion_hide_old_reminders(self):
        create_due_reminders(self.db, self.now)
        self.db.execute("UPDATE follow_ups SET due_at='2026-01-01T11:30:00+00:00' WHERE id=1")
        self.assertEqual(list_reminders(self.db), [])
        self.assertEqual(create_due_reminders(self.db, self.now), 1)
        self.db.execute("UPDATE follow_ups SET status='Completed' WHERE id=1")
        self.assertEqual(list_reminders(self.db), [])

    def test_timezone_is_required_for_now(self):
        with self.assertRaises(ValueError):
            create_due_reminders(self.db, datetime(2026, 1, 1))

    def test_worker_is_disabled_by_default_and_catches_up_when_enabled(self):
        async def scenario(path):
            with patch('database.connection.DB_PATH', path):
                async with lifespan(None):
                    with connection() as db:
                        self.assertEqual(db.execute('SELECT enabled FROM automation_settings').fetchone()[0], 0)
                        db.execute("INSERT INTO leads (name, status, created_at) VALUES ('Lead', 'New', '2026')")
                        db.execute("INSERT INTO follow_ups (lead_id, due_at, status) VALUES (1, '2020-01-01T00:00:00+00:00', 'Pending')")
                    run_check()
                    with connection() as db:
                        self.assertEqual(len(list_reminders(db)), 0)
                        db.execute('UPDATE automation_settings SET enabled=1')
                    run_check()
                    run_check()
                    with connection() as db:
                        self.assertEqual(len(list_reminders(db)), 1)
                        self.assertIsNotNone(db.execute('SELECT last_checked_at FROM automation_settings').fetchone()[0])
        with tempfile.TemporaryDirectory() as directory:
            asyncio.run(scenario(Path(directory) / 'isolated.db'))


if __name__ == '__main__':
    unittest.main()
