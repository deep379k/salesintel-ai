import unittest
import sqlite3
from unittest.mock import patch

from routes import assistant as main


class WorkspaceQuestionsTest(unittest.TestCase):
    def test_supported_wording(self):
        cases = {
            'tell me about total expenses': 'expenses',
            'How much have I spent?': 'expenses',
            'What is my total recorded revenue?': 'sales',
            'How many clients do I have?': 'customers',
            'How many qualified leads do I have?': 'qualified_leads',
            'How many leads are won?': 'won_leads',
            'Number of lost leads': 'lost_leads',
            'How many followups are pending?': 'followups',
            'How many completed follow-ups do I have?': 'completed_followups',
            'How many active campaigns do I have?': 'active_campaigns',
            'How many campaigns are completed?': 'completed_campaigns',
            'What is the value of my open pipeline?': 'pipeline',
            'Sales minus expenses': 'net',
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(main.route_workspace_question(question), expected)

    def test_unsupported_filters_are_not_ignored(self):
        for question in ('expenses last month', 'qualified leads for Alice', 'revenue 2024', 'profit margin', 'how many overdue follow ups are pending'):
            with self.subTest(question=question):
                self.assertIsNone(main.route_workspace_question(question))

    @patch.object(main, 'assistant_workspace_summary')
    def test_stage_answer_uses_saved_summary(self, summary):
        summary.return_value = {'stages': {'Qualified': {'count': 3, 'value': 50}}, 'sales': 0, 'expenses': 0, 'lead_count': 3, 'customer_count': 0, 'pending_followups': 0}
        result = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question='How many qualified leads do I have?'))
        self.assertEqual(result['answer']['value'], 3)
        self.assertEqual(result['answer']['value_type'], 'count')

    def test_date_filtered_transactions_and_validation(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE transactions (kind TEXT, amount REAL, transaction_date TEXT)')
        db.executemany('INSERT INTO transactions VALUES (?, ?, ?)', [
            ('Sale', 100, '2026-01-01'), ('Expense', 20, '2026-01-31'),
            ('Sale', 500, '2026-02-01'), ('Expense', 10, '2025-12-31'),
        ])
        with patch.object(main, 'connection', return_value=db):
            for question, expected in [('total sales', 100), ('total expenses', 20), ('net result', 80)]:
                with self.subTest(question=question):
                    payload = main.WorkspaceTextQuestion(question=question, start_date='2026-01-01', end_date='2026-01-31')
                    result = main.assistant_workspace_text_question(payload)
                    self.assertEqual(result['answer']['value'], expected)
                    self.assertIn('inclusive', result['answer']['period'])
            unsupported = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question='sales per customer', start_date='2026-01-01', end_date='2026-01-31'))
            self.assertFalse(unsupported['supported'])
            for start, end in [('2026-02-01', '2026-01-01'), ('2026-01-01', None)]:
                with self.assertRaises(main.HTTPException):
                    main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question='sales', start_date=start, end_date=end))
        db.close()

    def test_pipeline_date_range_uses_current_open_stages(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE leads (status TEXT, value REAL, created_at TEXT)')
        db.executemany('INSERT INTO leads VALUES (?, ?, ?)', [('New', 10, '2026-01-01T00:00:00+00:00'), ('Qualified', 25, '2026-01-31T23:59:59+00:00'), ('Won', 100, '2026-01-10T00:00:00+00:00'), ('Contacted', 50, '2026-02-01T00:00:00+00:00')])
        with patch.object(main, 'connection', return_value=db):
            answer = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question='open pipeline value', start_date='2026-01-01', end_date='2026-01-31'))['answer']
            self.assertEqual(answer['value'], 35)
            self.assertEqual(answer['value_type'], 'amount')
            self.assertIn('currently', answer['explanation'])
            self.assertIn('not recorded sales', answer['explanation'])
        db.close()

    def test_date_filtered_record_creation_and_current_stage(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE leads (status TEXT, created_at TEXT)')
        db.execute('CREATE TABLE customers (created_at TEXT)')
        db.executemany('INSERT INTO leads VALUES (?, ?)', [('Qualified', '2026-01-01T00:00:00+00:00'), ('Won', '2026-01-31T23:59:59+00:00'), ('Qualified', '2026-02-01T00:00:00+00:00')])
        db.executemany('INSERT INTO customers VALUES (?)', [('2026-01-31T23:59:59+00:00',), ('2025-12-31T23:59:59+00:00',)])
        with patch.object(main, 'connection', return_value=db):
            for question, expected in [('total leads', 2), ('qualified leads', 1), ('won leads', 1), ('total customers', 1)]:
                with self.subTest(question=question):
                    result = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question=question, start_date='2026-01-01', end_date='2026-01-31'))
                    self.assertEqual(result['answer']['value'], expected)
                    self.assertIn('UTC', result['answer']['explanation'])
                    if question == 'won leads': self.assertIn('currently', result['answer']['explanation'])
        db.close()

    def test_followup_due_dates_use_utc_and_current_status(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE follow_ups (status TEXT, due_at TEXT)')
        db.executemany('INSERT INTO follow_ups VALUES (?, ?)', [
            ('Pending', '2026-01-01T00:00:00+00:00'),
            ('Pending', '2026-02-01T01:00:00+02:00'),
            ('Pending', '2026-02-01T00:00:00+00:00'),
            ('Completed', '2026-01-15T12:00:00+00:00'),
        ])
        with patch.object(main, 'connection', return_value=db):
            for question, expected in [('pending follow ups', 2), ('completed follow ups', 1)]:
                with self.subTest(question=question):
                    answer = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question=question, start_date='2026-01-01', end_date='2026-01-31'))['answer']
                    self.assertEqual(answer['value'], expected)
                    self.assertEqual(answer['value_type'], 'count')
                    self.assertIn('due during', answer['explanation'])
                    self.assertIn('currently', answer['explanation'])
        db.close()

    def test_campaign_counts_by_status_and_start_date(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE campaigns (status TEXT, start_date TEXT)')
        db.executemany('INSERT INTO campaigns VALUES (?, ?)', [('Active', '2026-01-01'), ('Active', '2026-01-31'), ('Active', ''), ('Draft', '2026-01-15'), ('Completed', '2026-02-01')])
        with patch.object(main, 'connection', return_value=db):
            for question, expected in [('campaigns', 5), ('active campaigns', 3), ('draft campaigns', 1)]:
                with self.subTest(question=question):
                    answer = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question=question))['answer']
                    self.assertEqual(answer['value'], expected)
                    self.assertEqual(answer['value_type'], 'count')
            for question, expected in [('campaigns', 3), ('active campaigns', 2), ('completed campaigns', 0)]:
                with self.subTest(question=question):
                    answer = main.assistant_workspace_text_question(main.WorkspaceTextQuestion(question=question, start_date='2026-01-01', end_date='2026-01-31'))['answer']
                    self.assertEqual(answer['value'], expected)
                    self.assertIn('without a start date are excluded', answer['explanation'])
        db.close()


if __name__ == '__main__':
    unittest.main()
