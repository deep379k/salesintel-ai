import unittest
import sqlite3
from unittest.mock import patch
from datetime import datetime, timezone
from automation.scheduler import followup_queue
from routes.automation import get_followup_queue


class FollowupQueueTest(unittest.TestCase):
    def test_open_leads_without_pending_followup(self):
        db = sqlite3.connect(':memory:'); db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE leads (id INTEGER, name TEXT, company TEXT, status TEXT)')
        db.execute('CREATE TABLE follow_ups (id INTEGER, lead_id INTEGER, due_at TEXT, note TEXT, status TEXT)')
        db.executemany('INSERT INTO leads VALUES (?, ?, ?, ?)', [(1, 'Open', '', 'New'), (2, 'Scheduled', '', 'Qualified'), (3, 'Closed', '', 'Won'), (4, 'Completed only', '', 'Contacted')])
        db.executemany('INSERT INTO follow_ups VALUES (?, ?, ?, ?, ?)', [(1, 2, '2026-01-01T00:00:00+00:00', '', 'Pending'), (2, 4, '2026-01-01T00:00:00+00:00', '', 'Completed')])
        with patch('routes.automation.connection', return_value=db):
            result = get_followup_queue()
        self.assertEqual({lead['id'] for lead in result['without_followup']}, {1, 4})
        db.close()

    def test_queue_boundaries_status_timezone_and_invalid_dates(self):
        now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        def row(identifier, due, status='Pending'):
            return {'id': identifier, 'due_at': due, 'status': status}
        result = followup_queue([
            row(1, '2026-01-01T11:59:59+00:00'),
            row(2, '2026-01-01T17:30:00+05:30'),
            row(3, '2026-01-08T12:00:00+00:00'),
            row(4, '2026-01-08T12:00:01+00:00'),
            row(5, '2025-12-31T00:00:00+00:00', 'Completed'),
            row(6, 'not-a-date'), row(7, '2026-01-01T12:00:00'),
        ], now)
        self.assertEqual([item['id'] for item in result['overdue']], [1])
        self.assertEqual([item['id'] for item in result['upcoming']], [2, 3])
        self.assertEqual(result['excluded_invalid_dates'], 2)


if __name__ == '__main__':
    unittest.main()
