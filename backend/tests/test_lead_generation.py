import sqlite3
import unittest
from fastapi import HTTPException
from services.lead_generation import list_candidates, create_from_customer


class LeadGenerationTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, company TEXT, email TEXT)')
        self.db.execute('CREATE TABLE leads (id INTEGER PRIMARY KEY, name TEXT, company TEXT, email TEXT, status TEXT, value REAL, created_at TEXT, customer_id INTEGER)')
        self.db.executemany('INSERT INTO customers VALUES (?, ?, ?, ?)', [(1, 'First', 'Co', 'a@example.com'), (2, 'Second', '', 'B@example.com'), (3, 'Third', '', '')])
        self.db.execute("INSERT INTO leads VALUES (1, 'Existing', '', ' b@example.com ', 'New', 0, '', NULL)")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_candidates_exclude_matching_email_and_created_lead(self):
        self.assertEqual([row['id'] for row in list_candidates(self.db)], [1, 3])
        created = create_from_customer(self.db, 1)
        self.db.commit()
        lead = self.db.execute('SELECT * FROM leads WHERE id=?', (created['id'],)).fetchone()
        self.assertEqual((lead['name'], lead['status'], lead['value'], lead['customer_id']), ('First', 'New', 0, 1))
        self.assertEqual([row['id'] for row in list_candidates(self.db)], [3])
        with self.assertRaises(HTTPException) as error:
            create_from_customer(self.db, 1)
        self.assertEqual(error.exception.status_code, 409)
        self.db.rollback()
        with self.assertRaises(HTTPException) as missing:
            create_from_customer(self.db, 99)
        self.assertEqual(missing.exception.status_code, 404)


if __name__ == '__main__':
    unittest.main()
